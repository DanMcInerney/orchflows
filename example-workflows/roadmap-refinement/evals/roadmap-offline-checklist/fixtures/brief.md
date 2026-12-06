# Approved field checklist specification v1

- R1. An authorized inspector can add a checklist item while offline. Trim surrounding whitespace. After trimming, accept 1–80 ASCII characters. Blank or longer input is invalid.
- R2. After a successful local commit, display confirmation, clear the draft, and show the item once. After termination and relaunch it still appears once with its stable ID. If committing fails, the draft remains, no new item appears, and retry can create it once.
- R3. A device may later sync authorized items to a second device. The authority and concurrent-edit policy have not been selected. The person responsible for architecture owns both decisions.
- R4. Revoked devices cannot upload newly queued changes. The expected handling of already propagated data is undecided.
- Q1. The first increment has to run on Android with no service connection. Dependencies and storage are open decisions.

The signed spec is canonical. The desktop prototype is evidence only.
