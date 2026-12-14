# retry_v1

Sent once, as a follow-up user message, when a reply fails validation. The
model's bad reply is sent back to it just before this, so it can see what to
fix. A plain resend would not help: labelling runs at temperature 0, so the
same input gives the same wrong reply. `{{errors}}` is filled in with what
Pydantic rejected.

<!-- message -->

Your reply was not valid: {{errors}}

Reply again with only the corrected JSON object. Use only the allowed values and only SKU codes from the list.
