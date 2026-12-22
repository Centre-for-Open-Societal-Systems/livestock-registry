"""The ingestion pipeline's enrichers. OpenG2P requires every semantic pattern to name one.

A Farmer notice that names the farmer only (by Farmer ID) gets the farmer's details here, by a signed,
consented DCI search of the Farmer Registry whose signed answer is verified. The data model's template then
maps them as it maps a notice that carries them. The db-seed image loads this one file for the sample
loader, without the platform.
"""
from __future__ import annotations

import json
import logging
import os
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit
from uuid import uuid4

import httpx
import jwt
from jwt.utils import base64url_encode

try:
    from openg2p_registry_core.interfaces import G2PPayloadEnricherInterface
except ImportError:  # the db-seed image
    G2PPayloadEnricherInterface = object

_logger = logging.getLogger("g2p-payload-enricher-service")

MAX_RESPONSE_BYTES = 1024 * 1024
MAX_AGE_SECONDS, CLOCK_SKEW_SECONDS, TIMEOUT_SECONDS = 300, 30, 8.0


class FarmerSearchError(ValueError):
    """Why the search gave no farmer. ``absent``: the Farmer Registry has no approved farmer to give.

    The text is stored on the ingestion row and logged: it never holds a Farmer or Fayda number, a key or a token.
    """

    def __init__(self, message, absent=False):
        super().__init__(message)
        self.absent = absent


def setting(name, default=""):
    """The one place the Farmer Registry environment variables are read."""
    return (os.environ.get("REGISTRY_FARMER_REFERENCE_" + name) or default).strip()


def _required(name):
    value = setting(name)
    if not value:
        raise FarmerSearchError(f"The Farmer Registry search is not configured: "
                                f"REGISTRY_FARMER_REFERENCE_{name} is not set")
    return value


def canonical(value) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode()


def _algorithm(name):
    value = setting(name, "RS256")
    if value not in ("RS256", "EdDSA"):
        raise FarmerSearchError(f"REGISTRY_FARMER_REFERENCE_{name} must be RS256 or EdDSA")
    return value


def sign(value: bytes, detached=True) -> str:
    """This registry's JWS over the bytes, with the Farmer Registry lookup key."""
    signed = jwt.api_jws.PyJWS().encode(
        value, Path(_required("SIGNING_KEY_FILE")).read_text(), algorithm=_algorithm("SIGNING_ALGORITHM"),
        headers={"kid": _required("SIGNING_KID")})
    protected, payload, signature = signed.split(".")
    return f"{protected}..{signature}" if detached else signed


def build_request(farmer_id=None, fin=None) -> dict:
    """The signed DCI search for the one approved farmer, active or inactive, with this Farmer ID, or (sample
    loader) this FIN."""
    now = datetime.now(timezone.utc)
    timestamp = now.isoformat()
    subject = {"type": "farmer_id", "value": farmer_id} if farmer_id else {"type": "fayda_fin", "value": fin}
    consent = {
        "@context": "https://openg2p.org/contexts/consent_object.jsonld",
        "@type": "ConsentObject", "jti": uuid4().hex, "aud": _required("CONSENT_AUDIENCE"),
        "data_controller": _required("CONSENT_CONTROLLER"),
        "data_scopes": [scope.strip() for scope in _required("CONSENT_SCOPES").split(",") if scope.strip()],
        "fetch_type": "oneshot", "issued_at": timestamp,
        "purpose": {"code": _required("CONSENT_PURPOSE"), "text": "Farmer reference approval"},
        "subject_id": subject,
        "validity": {"valid_from": timestamp, "valid_until": (now + timedelta(minutes=5)).isoformat()},
    }
    query = {"record_status": {"$in": ["ACTIVE", "INACTIVE"]}}
    query["functional_record_id" if farmer_id else "foundational_id"] = {"$eq": subject["value"]}
    header = {"version": "1.0.0", "message_id": uuid4().hex, "message_ts": timestamp, "action": "search",
              "sender_id": _required("SENDER_ID"), "receiver_id": _required("SOURCE_ID"), "total_count": 1,
              "is_msg_encrypted": False}
    message = {"transaction_id": uuid4().hex, "search_request": [{
        "reference_id": uuid4().hex, "timestamp": timestamp, "locale": "eng", "search_criteria": {
            "version": "1.0.0", "reg_type": "Farmer", "reg_record_type": "Farmer", "query_type": "expression",
            "query": {"type": "expression", "value": {"expression": {"query": query}}},
            "authorize": {"consent_jws": sign(canonical(consent), detached=False)}}}]}
    return {"signature": sign(canonical({"header": header, "message": message})),
            "header": header, "message": message}


def _verify_signature(body) -> None:
    """Only the configured key and algorithm are accepted; key claims inside the signature are ignored."""
    kid, algorithm = _required("SOURCE_KID"), _algorithm("SOURCE_ALGORITHM")
    key = Path(_required("SOURCE_PUBLIC_KEY_FILE")).read_text()
    try:
        signature = body["signature"]
        left, middle, right = signature.split(".")
        protected = jwt.get_unverified_header(signature)
        critical = protected.get("crit", [])
        if middle or protected.get("kid") != kid or protected.get("alg") != algorithm or set(critical) - {"b64"}:
            raise ValueError
        signed = canonical({"header": body["header"], "message": body["message"]})
        if protected.get("b64", True) is False:
            jwt.api_jws.PyJWS().decode_complete(signature, key, algorithms=[algorithm], detached_payload=signed)
        else:
            attached = f"{left}.{base64url_encode(signed).decode('ascii')}.{right}"
            jwt.api_jws.PyJWS().decode_complete(attached, key, algorithms=[algorithm])
    except (jwt.PyJWTError, ValueError, TypeError, KeyError, AttributeError) as error:
        raise FarmerSearchError("The Farmer Registry's answer is not signed by the Farmer Registry "
                                f"({type(error).__name__})") from None


def verify_answer(body, request) -> list:
    """The records of a signed answer to this very request, made with consent and signature checks on."""
    _verify_signature(body)
    refused = "The Farmer Registry's answer could not be accepted: "
    try:
        header, message = body["header"], body["message"]
        meta = header.get("meta") or {}
        wrong = [name for name, bad in (
            ("version", header.get("version") != "1.0.0"),
            ("is_msg_encrypted", header.get("is_msg_encrypted", False) is not False),
            ("status", header.get("status") != "succ"),
            ("sender_id", header.get("sender_id") != request["header"]["receiver_id"]),
            ("receiver_id", header.get("receiver_id") != request["header"]["sender_id"]),
            ("action", header.get("action") != "search"),
            ("message_id", header.get("message_id") != request["header"]["message_id"]),
            ("transaction_id", message.get("transaction_id") != request["message"]["transaction_id"]),
            ("signature_validation", meta.get("signature_validation") != "enabled"),
            ("consent_enforcement", meta.get("consent_enforcement") != "enabled")) if bad]
        if wrong:
            status = " ".join(f"{key}={str(header[key])[:60]}" for key in
                              ("status", "status_reason_code", "status_reason_message") if header.get(key))
            raise FarmerSearchError(refused + f"its header differs in {', '.join(wrong)} ({status})")
        sent = datetime.fromisoformat(header["message_ts"].replace("Z", "+00:00"))
        age = (datetime.now(timezone.utc) - sent).total_seconds()
        item, = message["search_response"]
        if (not -CLOCK_SKEW_SECONDS <= age <= MAX_AGE_SECONDS or item["status"] != "succ"
                or item["reference_id"] != request["message"]["search_request"][0]["reference_id"]):
            raise FarmerSearchError(refused + "it is out of date, failed or answers another search")
        records = item["data"]["reg_records"]
        if not isinstance(records, list) or len(records) > 1:
            raise FarmerSearchError(refused + "it does not name exactly one farmer")
        return records
    except FarmerSearchError:
        raise
    except (TypeError, KeyError, ValueError, AttributeError) as error:
        raise FarmerSearchError(refused + f"it is incomplete ({type(error).__name__})") from None


def search_farmer(farmer_id=None, fin=None) -> dict:
    """The farmer_reference block of the one approved farmer with this Farmer ID, or this FIN."""
    if farmer_id is not None and not re.fullmatch(r"FR-[0-9]{10}", str(farmer_id)):
        raise FarmerSearchError("Farmer ID: enter FR- followed by exactly 10 digits, preserving leading zeroes")
    url = _required("DCI_URL")
    parsed = urlsplit(url)
    if (parsed.username or parsed.password or parsed.query or parsed.fragment or not parsed.hostname
            or parsed.scheme not in ("https", "http")):
        raise FarmerSearchError("REGISTRY_FARMER_REFERENCE_DCI_URL is not a service URL")
    subject = "this Farmer ID" if farmer_id else "this FIN"  # the platform logs these errors
    try:
        request = build_request(farmer_id, fin)
        # Redirects may leak the signed identity and consent to another endpoint.
        with httpx.Client(timeout=TIMEOUT_SECONDS, follow_redirects=False) as client:
            with client.stream("POST", url, json=request) as response:
                response.raise_for_status()
                raw = bytearray()
                for chunk in response.iter_bytes():
                    raw.extend(chunk)
                    if len(raw) > MAX_RESPONSE_BYTES:
                        raise FarmerSearchError("The Farmer Registry's answer is too large")
        body = json.loads(raw)
    except FarmerSearchError:
        raise
    except (httpx.HTTPError, OSError, ValueError, TypeError) as error:
        status = getattr(getattr(error, "response", None), "status_code", "")
        raise FarmerSearchError(f"The Farmer Registry could not be searched "
                                f"({type(error).__name__} {status})".replace(" )", ")")) from None
    records = verify_answer(body, request)
    if not records:
        raise FarmerSearchError(f"No approved farmer with {subject} is in the Farmer Registry", absent=True)
    try:
        profile = records[0]["farmer_reference"]
        matches = profile["farmer_id"] == farmer_id if farmer_id else profile["fin"] == fin
        approved = datetime.fromisoformat(profile["approved_at"].replace("Z", "+00:00"))
        current = approved <= datetime.now(timezone.utc) + timedelta(seconds=CLOCK_SKEW_SECONDS)
        if not matches or not re.fullmatch(r"FR-[0-9]{10}", profile["farmer_id"]):
            raise FarmerSearchError(f"The Farmer Registry answered {subject} with another farmer")
        source_id = profile["source_record_id"]
        if (not isinstance(source_id, str) or not source_id.strip() or len(source_id) > 200
                or profile["record_status"] not in ("ACTIVE", "INACTIVE") or not current):
            raise FarmerSearchError(f"The farmer with {subject} is not approved in the Farmer Registry", absent=True)
    except (TypeError, KeyError, ValueError, AttributeError) as error:
        if isinstance(error, FarmerSearchError):
            raise
        raise FarmerSearchError("The Farmer Registry's answer lacks the farmer_reference details "
                                f"({type(error).__name__})") from None
    return profile


def _farmer_model():
    from importlib import import_module

    return import_module("openg2p_registry_extensions.register_domain.models").G2PRegisterFarmer


class G2PFarmerEnricherService(G2PPayloadEnricherInterface):
    """A Farmer notice without the farmer's details gets them from the Farmer Registry.

    An inactive farmer who is not here is not added (the platform would add them as active)."""

    def enrich(self, data: dict, session) -> dict:
        if not data.get("farmer_reference"):
            data = {**data, "farmer_reference": search_farmer(str(data.get("farmer_id") or ""))}
        reference = data["farmer_reference"]
        if isinstance(reference, dict) and reference.get("record_status") == "INACTIVE":
            from sqlalchemy import select

            farmer = _farmer_model()
            here = session.execute(select(farmer.internal_record_id).where(
                farmer.functional_record_id == data.get("farmer_id"))).first()
            if here is None:
                raise FarmerSearchError("The farmer is inactive in the Farmer Registry and is not added here",
                                        absent=True)
        return data


class G2PPassThroughEnricherService(G2PPayloadEnricherInterface):
    """Returns the payload unchanged; the data model's template does the mapping."""

    def enrich(self, data: dict, session) -> dict:
        _logger.info("Processing G2PPassThroughEnricherService")
        return data
