# .NET

- [Pointers and unsafe code in C#](unsafe-code-and-pointers.md): `unsafe`, typed pointers against `void*`, `nint` and pointers, `fixed`, and `Span` over native memory.
- [Keeping secrets in .NET memory](secrets-in-memory.md): why a `string` can't hold a secret, `SecureString`, pinned arrays, `ZeroMemory`, and a buffer that wipes itself on `Dispose`.
- [JSON in .NET with System.Text.Json](system-text-json.md): writing and reading JSON, options and attributes, strict syntax but silent content mismatches, reusing options, subtypes, and a DTO of its own for the file.
- [System.Text.Json source generation](system-text-json-source-generation.md): reflection against a generated `JsonSerializerContext`, why build time helps start-up, trimming and obfuscators, and the silent fallback to reflection.
- [CurrentCulture and CurrentUICulture](culture-and-ui-culture.md): one culture formats numbers and dates, the other picks the language of resource strings, and machine text uses the invariant culture.
