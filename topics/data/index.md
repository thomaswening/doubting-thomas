# Data

- [Versioned file formats and migration chains](versioned-file-formats.md): a version field plus one migration step per change, what to do with a file from a newer release, and when to write migrated data back.
- [Persistence DTOs and domain objects](persistence-dtos.md): a record type of its own for a stored format, with fixed keys and a mapping to the domain object; three places per field, silent defaults and the round-trip test; one frozen record per format version.
