-- The Farmer ID message in English still says "exactly 12 digits" on databases seeded
-- before Farmer IDs became 10 digits. Seeds never overwrite a stored translation, so
-- correct the stored text. Only the exact old wording is replaced (a message an
-- administrator reworded is left alone); a second run finds nothing to change.
UPDATE registry_languages
   SET domain_translation = replace(
         domain_translation::text,
         'enter FR- followed by exactly 12 digits, preserving leading zeroes.',
         'enter FR- followed by exactly 10 digits (or exactly 12 for older IDs), preserving leading zeroes.')::json
 WHERE language_code = 'en'
   AND domain_translation::text LIKE '%enter FR- followed by exactly 12 digits, preserving leading zeroes.%';
