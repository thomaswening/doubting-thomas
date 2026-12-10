---
title: Persistence DTOs and domain objects
area: data
created: 2026-12-10
updated: 2026-12-10
prerequisites: [dotnet/system-text-json]
related: [data/versioned-file-formats, testing/golden-results-and-dependency-updates]
projects: []
tags: [dto, domain-model, file-format, mapping, system-text-json, round-trip-test, versioning]
---

# Persistence DTOs and domain objects

## TL;DR

- A stored or transmitted format, such as a save file or a message to another process, often gets **record types of its own**: plain data with fixed key names and no behaviour. The rest of the code works with the **domain object**, which may change freely. A **mapping**, `From(domain)` and `ToDomain()`, is the only code that knows both.

- The record protects the format from refactorings. When the C# property name is the key, renaming the property changes the file. Files written before the rename then load with a default in place of the stored value, and nothing reports it.

- The price: a new stored field touches **three places** (domain type, record, mapping). A forgotten mapping line falls back to a default **without an error**. One **round-trip test** per record type catches that.

- **Defaults live in the domain type.** The record takes its initial values from a default domain object, so the two can't disagree.

- For plain data without behaviour, in a format that will never be versioned, a separate record is overkill. `[JsonPropertyName]` on the type itself pins the keys, at the price of tying the type's shape to the file.

- With a **version field**, each format version gets its own frozen record type. Migration steps go from record to record, and only the newest record maps to the domain object.

## Key claims

- <a id="c1"></a>**C1.** A persistence DTO (here: the file record) exists only to be the stored or transmitted format. It has fixed key names and plain data, with no behaviour and no invariants. The domain object is what the rest of the code works with, and it may be renamed, restructured and given invariants. A mapping between them, such as `From(domain)` and `ToDomain()`, is the only code that knows both types.

- <a id="c2"></a>**C2.** If a property's C# name is its key, renaming the property changes the format. New files get the new key. Old files load without an error, and the renamed property gets its default value instead of the stored one. A naming policy such as camelCase does not help, because it still derives the key from the C# name. Only an explicit key, `[JsonPropertyName]` in System.Text.Json, survives the rename.

- <a id="c3"></a>**C3.** With a separate record, a change to the domain object's shape changes only the mapping. That covers renaming a property, changing its type (a `TimeSpan` in the domain, whole seconds in the file), splitting a class or adding an invariant. The file format changes only when the record changes, which makes every format change a deliberate edit.

- <a id="c4"></a>**C4.** The cost of a separate record: a new stored field touches three places, the domain type, the record and the mapping in both directions.

- <a id="c5"></a>**C5.** A forgotten mapping line fails silently. Missing in `From`, the record writes its own default under the key. Missing in `ToDomain`, the domain object keeps its constructor default. Neither throws, and `[JsonRequired]` doesn't help, because the key is in the file.

- <a id="c6"></a>**C6.** A round-trip test per record type catches a forgotten mapping line in either direction. It takes a domain object with every property set to a non-default value, maps it to the record, serializes, deserializes, maps back and compares every property. A field whose sample value equals its default slips through, so the test should also check that the sample differs from a default object in every property.

- <a id="c7"></a>**C7.** Defaults belong in one place, the domain type. The current record takes the initial values of its properties from a default domain object. A key missing from the file then maps to the same value a new domain object has, and a changed default needs only one edit.

- <a id="c8"></a>**C8.** For a type that is plain data, without behaviour or invariants, in a format that will never be versioned, a separate record adds a mapping with nothing to protect. The cheaper alternative is `[JsonPropertyName]` on the type's own properties. Its drawback: the type now serves two purposes. Every change to its shape is a format change, it can't hide its setters without serializer workarounds, and a property added without the attribute gets its C# name as key.

- <a id="c9"></a>**C9.** With a schema version field, each format version has its own record type, such as `SaveFileV1` and `SaveFileV2`. A record that has shipped is frozen. Migration steps go from record to record (`SaveFileV1.ToV2()`), and only the newest record maps to the domain object. A loader reads the version first, deserializes into the matching record, runs the steps up to the newest record and then maps once.

## Explanation

### Two types, two jobs

A game keeps its state in a domain object, `SaveGame`. It has behaviour (`LevelUp`) and an invariant (the level never drops below 1). It uses the types that suit the code, such as a `TimeSpan` for the time played. Over the years it will be renamed, split and extended, like any class.

The save file has a different job. A release written next year must still read the files written today. The file's keys and value types are a **contract** with every file already on a player's disk. A contract should change only when someone decides to change it.

Putting both jobs on one type means every refactoring of the domain object is also a format change ([C2](#c2)). The [System.Text.Json note](../dotnet/system-text-json.md#c10) shows the effect: rename `Servings` to `PortionCount` in C#, and every old file loads with `0`. A separate record splits the two jobs ([C1](#c1)):

```mermaid
flowchart LR
    file["save.json<br/>keys are the contract"]
    rec["SaveFileV2<br/>record: plain data,<br/>fixed keys"]
    dom["SaveGame<br/>domain object:<br/>behaviour, invariants"]
    file -- "JsonSerializer<br/>.Deserialize" --> rec
    rec -- "JsonSerializer<br/>.Serialize" --> file
    rec -- "ToDomain()" --> dom
    dom -- "From(game)" --> rec
```

Only the mapping in the middle knows both sides. Renaming `PlayTime` to `TimePlayed` in `SaveGame` breaks the compiler in `From` and `ToDomain`. You fix two lines, and the file stays as it was ([C3](#c3)). The record changes only when you change the format on purpose.

In .NET terms, the record plays the role for the file that a ViewModel plays for a view: a type shaped for one consumer, with code that copies values in and out.

### Where the term comes from, and when it is not worth it

Martin Fowler named the **Data Transfer Object** in *Patterns of Enterprise Application Architecture*. There it carries data between processes, to reduce the number of remote calls. An *assembler* copies values between the DTO and the domain objects, which is the mapping above. A message on the wire is the original case.

Fowler also warns against DTOs that never leave one process (*Local DTO*): the mapping is real work and buys nothing when no boundary is crossed. A file is a boundary in time rather than in space. A later release, with a different domain model, reads what this release wrote. That is the case where the mapping pays for itself. Mark Seemann makes the same point for every boundary of an application: what crosses it (input, output, serialized data) is plain structured data. It can't keep the invariants a domain object keeps, so it should be turned into proper objects at the edge.

### The cost, and how to contain it

The separation has two costs.

**Three places per field** ([C4](#c4)). A new stored field means a property on `SaveGame`, a property with a key on the record, and a line in each of `From` and `ToDomain`. The code is simple. It is easy to write and easy to review, but each place is a chance to forget one.

**Silent defaults** ([C5](#c5)). Forgetting is the real danger, because nothing reports it. Suppose `From` lacks the line `Level = game.Level`. The record keeps its own initial value, writes `"level": 1` into the file, and loads it back as 1. Every player is back at level 1 after the next save, and no exception, warning or missing key points to it.

A **round-trip test** per record type catches it ([C6](#c6)). It builds a domain object in which every property differs from its default, sends it through `From`, the serializer and `ToDomain`, and compares property by property. A forgotten line in either direction returns a default, and the comparison fails. The test compares by reflection over the domain type's properties, so it covers a new property without being edited. It also asserts that the sample differs from a default object in every property. Without that check, a new property left at its default in the sample would pass the comparison whatever the mapping does.

The round-trip test checks the mapping, not the format. It would still pass if someone changed a key on the record, because both directions would use the new key. A golden file, written by hand from the format's description, checks the format ([golden results](../testing/golden-results-and-dependency-updates.md#c6)).

### Where defaults live

A key can be missing from a file: the file is older than the field, or someone edited it by hand. Then the record's property keeps its initial value. If the record has its own initial values, the defaults exist twice, once in the domain type and once in the record. Sooner or later someone changes one of them.

So the domain type owns them ([C7](#c7)). The record reads its initial values from a default `SaveGame`:

```csharp
private static readonly SaveGame Defaults = new();

[JsonPropertyName("level")]
public int Level { get; init; } = Defaults.Level;
```

A new game written to disk and a file without a `"level"` key now give the same level, and changing the default means editing `SaveGame` alone. This applies to the *current* record only. A frozen old record keeps the literal defaults of the release that wrote it (see below).

### When one type is enough

Not every stored type needs a twin ([C8](#c8)). An entry in a high-score table is plain data: public getters and setters, no rules, no behaviour. If its format will never get a version field, a separate record would copy the same properties one to one and protect nothing.

Then pin the keys on the type itself:

```csharp
public class HighScore
{
    [JsonPropertyName("name")]
    public string Name { get; set; } = "";

    [JsonPropertyName("points")]
    public int Points { get; set; }

    [JsonPropertyName("seconds")]
    public int Seconds { get; set; }
}
```

A rename of `Points` to `Score` now keeps the key `"points"` ([C2](#c2)). The drawback is that the type has two masters. It can't swap `Seconds` for a `TimeSpan` without changing the file, can't hide a setter without `[JsonInclude]`, and a property added later without the attribute gets its C# name as key. Once the type grows rules or behaviour, or once its format gets a version, split it.

### Versions and migration

When the format changes, the version field and the migration chain of [versioned file formats](versioned-file-formats.md#c1) fit onto the records directly ([C9](#c9)):

- **One record per version.** `SaveFileV1` stored the time played in minutes, `SaveFileV2` in seconds. Each record describes exactly one format.
- **Frozen once shipped.** Files of version 1 exist on disk, so `SaveFileV1` never changes again. It keeps its own literal defaults, not the domain's: the domain type may change its defaults later, and a version-1 file must still read as it did.
- **Steps between records.** `SaveFileV1.ToV2()` is the migration step from version 1 to 2. It knows two neighbouring formats and nothing else.
- **One mapping to the domain.** Only the newest record has `ToDomain()` and `From`. The domain object never learns that old formats existed.

```mermaid
flowchart LR
    f1["save.json<br/>version 1"] --> r1["SaveFileV1"]
    r1 -- "ToV2()" --> r2["SaveFileV2"]
    f2["save.json<br/>version 2"] --> r2
    r2 -- "ToDomain()" --> dom["SaveGame"]
```

The next format change adds `SaveFileV3` and `SaveFileV2.ToV3()`. It moves `From` and `ToDomain` to `SaveFileV3`. `SaveFileV2` then only keeps its migration step.

## Examples

### The rename that loses a value

A class without a separate record, written with a camelCase naming policy. A later release renames `HitPoints` to `Health`.

```csharp
class Hero    { public int HitPoints { get; set; } = 100; }   // release 1
class HeroNew { public int Health    { get; set; } = 100; }   // release 2, after the rename

var options = new JsonSerializerOptions { PropertyNamingPolicy = JsonNamingPolicy.CamelCase };

string json = JsonSerializer.Serialize(new Hero { HitPoints = 40 }, options);
Console.WriteLine(json);

var loaded = JsonSerializer.Deserialize<HeroNew>(json, options)!;
Console.WriteLine($"Health = {loaded.Health}");
```

Expected output:

```text
{"hitPoints":40}
Health = 100
```

The naming policy turned `HitPoints` into `hitPoints`, but it still followed the C# name. After the rename, the reader looks for `"health"`, skips `"hitPoints"` and keeps the default ([C2](#c2)).

### Domain object, record and mapping

The domain object, with behaviour and an invariant:

```csharp
public class SaveGame
{
    private int _level = 1;

    public string PlayerName { get; set; } = "Player";

    public int Level
    {
        get => _level;
        set => _level = value >= 1
            ? value
            : throw new ArgumentOutOfRangeException(nameof(value), "Level starts at 1.");
    }

    public TimeSpan PlayTime { get; set; } = TimeSpan.Zero;

    public void LevelUp() => Level++;
}
```

The file record for version 2, with its defaults taken from the domain type ([C7](#c7)):

```csharp
public sealed record SaveFileV2
{
    private static readonly SaveGame Defaults = new();

    [JsonPropertyName("version")]
    public int Version { get; init; } = 2;

    [JsonPropertyName("playerName")]
    public string PlayerName { get; init; } = Defaults.PlayerName;

    [JsonPropertyName("level")]
    public int Level { get; init; } = Defaults.Level;

    [JsonPropertyName("playSeconds")]
    public long PlaySeconds { get; init; } = (long)Defaults.PlayTime.TotalSeconds;

    public static SaveFileV2 From(SaveGame game) => new()
    {
        PlayerName = game.PlayerName,
        Level = game.Level,
        PlaySeconds = (long)game.PlayTime.TotalSeconds,
    };

    public SaveGame ToDomain() => new()
    {
        PlayerName = PlayerName,
        Level = Level,
        PlayTime = TimeSpan.FromSeconds(PlaySeconds),
    };
}
```

Using it:

```csharp
var game = new SaveGame { PlayerName = "Ada", Level = 7, PlayTime = TimeSpan.FromSeconds(4321) };
Console.WriteLine(JsonSerializer.Serialize(SaveFileV2.From(game)));

var fromSparseFile = JsonSerializer.Deserialize<SaveFileV2>("""{"version":2}""")!.ToDomain();
Console.WriteLine($"{fromSparseFile.PlayerName} {fromSparseFile.Level} {fromSparseFile.PlayTime}");
```

Expected output:

```text
{"version":2,"playerName":"Ada","level":7,"playSeconds":4321}
Player 1 00:00:00
```

The second line comes from a file with no keys but the version. Every property falls back to the domain type's default ([C7](#c7)).

### The round-trip test

An xUnit test that catches a forgotten mapping line in either direction ([C6](#c6)):

```csharp
[Fact]
public void SaveFileV2_round_trips_every_property()
{
    var sample = new SaveGame { PlayerName = "Ada", Level = 7, PlayTime = TimeSpan.FromSeconds(4321) };
    var defaults = new SaveGame();

    string json = JsonSerializer.Serialize(SaveFileV2.From(sample));
    SaveGame back = JsonSerializer.Deserialize<SaveFileV2>(json)!.ToDomain();

    foreach (var property in typeof(SaveGame).GetProperties())
    {
        // The sample must differ from the default, or a missing line would go unnoticed.
        Assert.NotEqual(property.GetValue(defaults), property.GetValue(sample));
        Assert.Equal(property.GetValue(sample), property.GetValue(back));
    }
}
```

Result: the test passes. Delete `Level = game.Level` from `From` and it fails on `Level`: expected 7, actual 1. A new property `Gold` on `SaveGame` makes it fail on the first assertion until the sample sets `Gold` to something other than its default. That reminds you of the record and the mapping too.

### Migrating from version 1

The frozen record of version 1, which stored minutes, and its migration step ([C9](#c9)):

```csharp
public sealed record SaveFileV1
{
    [JsonPropertyName("version")]
    public int Version { get; init; } = 1;

    [JsonPropertyName("playerName")]
    public string PlayerName { get; init; } = "Player";

    [JsonPropertyName("level")]
    public int Level { get; init; } = 1;

    [JsonPropertyName("playMinutes")]
    public int PlayMinutes { get; init; }

    public SaveFileV2 ToV2() => new()
    {
        PlayerName = PlayerName,
        Level = Level,
        PlaySeconds = PlayMinutes * 60L,
    };
}

public static class SaveStore
{
    public static SaveGame Load(string json)
    {
        int version = JsonNode.Parse(json)?["version"]?.GetValue<int>() ?? 1;

        SaveFileV2 current = version switch
        {
            1 => JsonSerializer.Deserialize<SaveFileV1>(json)!.ToV2(),
            2 => JsonSerializer.Deserialize<SaveFileV2>(json)!,
            _ => throw new NotSupportedException(
                $"Save file version {version} is newer than this release."),
        };

        return current.ToDomain();
    }
}
```

Loading a version-1 file:

```csharp
var old = SaveStore.Load("""{"version":1,"playerName":"Ada","level":3,"playMinutes":90}""");
Console.WriteLine($"{old.PlayerName} {old.Level} {old.PlayTime}");
```

Expected output:

```text
Ada 3 01:30:00
```

A file without a version key counts as version 1 here, because version 1 is the format that came before the field existed. A file from a newer release throws. The caller then starts with defaults and never writes over that file ([C4 of versioned file formats](versioned-file-formats.md#c4)).

## Good habits

- Give a stored format its own record type once the domain object has behaviour, invariants or a shape of its own ([C1](#c1), [C3](#c3); Fowler, *Data Transfer Object*; Seemann, *At the Boundaries*).

- Put `[JsonPropertyName]` on every property of a type that is stored, whether it is a record or the type itself ([C2](#c2), [C8](#c8); Microsoft Learn, "Customize property names").

- Write one round-trip test per record type, with a sample that differs from the defaults in every property ([C6](#c6)).

- Take the current record's initial values from a default domain object ([C7](#c7)).

- Never edit a record type that has shipped. Add the next version and a migration step ([C9](#c9)).

## Pitfalls

- **Relying on a naming policy.** camelCase looks like a fixed format, but it follows the C# name through every rename ([C2](#c2)).

- **Expecting `[JsonRequired]` to catch a forgotten mapping line.** The key is in the file, with a default value in it ([C5](#c5)).

- **A round-trip sample that uses defaults.** A property left at its default in the test comes back equal whether it was mapped or not ([C6](#c6)).

- **Defaults in two places.** A record with its own literal initial values drifts from the domain type the first time someone changes a default ([C7](#c7)).

- **Editing an old record to "fix" it.** Files of that version are already on disk, and the record is their only description in code ([C9](#c9)).

- **A twin for every type.** A separate record for a bag of four integers that will never be versioned is mapping code with nothing to protect ([C8](#c8)).

## Exercises

1. **Predict.** In `SaveFileV2.ToDomain()`, the line `Level = Level` is missing. A player at level 7 saves and loads. What level do they have, and does anything throw?

   <details><summary>Solution</summary>

   Level 1, and nothing throws. `From` wrote `"level": 7` and the record read it back, but `ToDomain` never copied it, so the new `SaveGame` keeps its default ([C5](#c5)). The round-trip test fails on `Level` ([C6](#c6)).

   </details>

2. **Decide.** Which of these gets a separate file record: (a) a high-score table of names and points, stored once and never versioned; (b) a player's inventory, whose items have rules about stacking and weight, in a format that already had two versions?

   <details><summary>Solution</summary>

   (a) needs none: plain data, no behaviour, no versions. `[JsonPropertyName]` on its own type is enough ([C8](#c8)). (b) gets one record per format version, with migration steps between them, and only the newest maps to the domain type ([C1](#c1), [C9](#c9)).

   </details>

3. **Extend.** Version 3 stores the player's gold. List every type and method you add or change.

   <details><summary>Solution</summary>

   Add `Gold` to `SaveGame` (with its default). Add the record `SaveFileV3` with `"gold"`, its initial values from `Defaults` ([C7](#c7)), and `From` and `ToDomain`. Add `SaveFileV2.ToV3()`, which sets `Gold` to the domain default for old files, and remove `From` and `ToDomain` from `SaveFileV2` ([C9](#c9)). In the loader, add the case `3`, make `2` run `ToV3()` and make `1` run `ToV2().ToV3()`. Add a round-trip test for `SaveFileV3` and set `Gold` in its sample ([C6](#c6)).

   </details>

## Sources

- Martin Fowler, [Data Transfer Object](https://martinfowler.com/eaaCatalog/dataTransferObject.html), from *Patterns of Enterprise Application Architecture*, Addison-Wesley, 2002: the DTO, the assembler that maps it to domain objects, and the DTO as the place that holds serialization.
- Martin Fowler, [Local DTO](https://martinfowler.com/bliki/LocalDTO.html), 2004: why DTOs inside one process are usually not worth their mapping cost.
- Martin Fowler, [Tolerant Reader](https://martinfowler.com/bliki/TolerantReader.html), 2011: keep the code that reads a payload in one place, such as a DTO.
- Mark Seemann, [At the Boundaries, Applications are Not Object-Oriented](https://blog.ploeh.dk/2011/05/31/AttheBoundaries,ApplicationsareNotObject-Oriented/), 2011: data that crosses a boundary is structured data without invariants, translated into domain objects at the edge.
- Eric Evans, *Domain-Driven Design*, Addison-Wesley, 2003, chapter 4 "Isolating the Domain": keep the domain model free of infrastructure concerns such as storage.
- Microsoft Learn, [How to customize property names and values with System.Text.Json](https://learn.microsoft.com/en-us/dotnet/standard/serialization/system-text-json/customize-properties): the default key is the property name, a naming policy derives the key from it, and `[JsonPropertyName]` takes precedence over the policy.
- Microsoft Learn, [Handle unmapped members during deserialization](https://learn.microsoft.com/en-us/dotnet/standard/serialization/system-text-json/missing-members): unknown keys are ignored by default.
- Claude session at work, 2026-12-10.
