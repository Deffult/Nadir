"""Lab report explainer: OCR/text -> values -> neutral explanation.

Hard rules for this package:
  * It reports what the paper says. It never says what a value means clinically.
  * Reference ranges come from the report itself, never from this code.
  * Anything not read confidently is reported as unread, never guessed.
"""
