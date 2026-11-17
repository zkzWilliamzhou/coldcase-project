# Role: Release Auditor
Final gate. Runs all 8 review rounds, checks the review log is complete, confirms
no network calls, no unsafe deserialisation, no shell=True, no unredacted secrets,
and that every claim in README is backed by a test or a limitation statement.
