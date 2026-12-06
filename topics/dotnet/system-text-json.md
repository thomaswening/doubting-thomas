---
title: JSON in .NET with System.Text.Json
area: dotnet
created: 2026-11-30
updated: 2026-11-30
prerequisites: []
related: [dotnet/system-text-json-source-generation, testing/golden-results-and-dependency-updates, data/versioned-file-formats]
projects: []
tags: [system-text-json, json, serialization, newtonsoft-json, polymorphism]
---

# JSON in .NET with System.Text.Json

## TL;DR

- `JsonSerializer.Serialize(value)` turns an object into a JSON string, `JsonSerializer.Deserialize<T>(json)` turns it back. Both work on **public properties**; fields are left out by default.

- The defaults are **strict and quiet at once**. Strict: comments, trailing commas and numbers in quotes throw `JsonException`. Quiet: a key that matches no property, in a different case or misspelt, is skipped, and a missing key leaves the property at its default. Nothing reports it.

- Behaviour is set in a `JsonSerializerOptions` object, or per property with attributes. `[JsonPropertyName]` pins a key, `[JsonIgnore]` leaves a property out, `[JsonRequired]` makes a missing key an error.

- Create the options **once and reuse them**: they cache what they learn about each type, and they can't be changed after the first call.

- A value is written as its **declared type**. A `Circle` in a `Shape` variable loses its circle properties unless the base type names its subtypes with `[JsonDerivedType]`.

- For files, serialize a **type of its own**, a DTO, rather than the domain model. The domain model then needs no serializer attributes, and its refactorings change only the mapping, not the file.

## Key claims

- <a id="c1"></a>**C1.** By default, `JsonSerializer` writes and reads the public properties of a type, those with a public getter, and ignores fields. `[JsonIgnore]` leaves a property out, and `IncludeFields = true` or `[JsonInclude]` on a field takes fields in.

- <a id="c2"></a>**C2.** By default, the JSON key is the C# property name unchanged (`"Servings"`), and matching keys to properties on reading is case-sensitive. A key that matches no property is skipped without an error. `PropertyNameCaseInsensitive = true` makes the match case-insensitive.

- <a id="c3"></a>**C3.** A property whose key is missing from the JSON keeps the value the constructor gave it, without an error. `[JsonRequired]` on the property, or the C# `required` modifier, makes a missing key throw `JsonException`.

- <a id="c4"></a>**C4.** By default, the reader accepts only standard JSON. Comments, a trailing comma, a number in quotes (`"4"` for an `int`) and `null` for a non-nullable value type all throw `JsonException`. `ReadCommentHandling = JsonCommentHandling.Skip`, `AllowTrailingCommas = true` and `NumberHandling = JsonNumberHandling.AllowReadingFromString` relax the first three.

- <a id="c5"></a>**C5.** `new JsonSerializerOptions(JsonSerializerDefaults.Web)` starts from web defaults: camelCase keys, case-insensitive matching on reading, and numbers allowed in quotes.

- <a id="c6"></a>**C6.** Enums are written as their numeric value by default. `JsonStringEnumConverter`, added to the options' `Converters`, writes and reads their names instead.

- <a id="c7"></a>**C7.** To create an object on reading, the serializer uses a public parameterless constructor and then the setters, `init` setters included. A private setter is skipped unless the property has `[JsonInclude]`. A type without a parameterless constructor, such as a positional record, is created through its single public constructor, whose parameters are matched to keys by name.

- <a id="c8"></a>**C8.** A `JsonSerializerOptions` instance caches the metadata it builds for each type and becomes read-only after its first use: changing a property then throws `InvalidOperationException`. Create one instance and reuse it for every call. A new instance per call rebuilds that metadata every time.

- <a id="c9"></a>**C9.** The serializer writes a value as the type it is declared as. A `Circle` serialized through a variable of type `Shape` is written with `Shape`'s properties only. Declared as `object`, it is written with all its run-time properties. `[JsonDerivedType(typeof(Circle), "circle")]` on `Shape` writes a `"$type"` discriminator and reads it back as a `Circle`.

- <a id="c10"></a>**C10.** `[JsonPropertyName("servings")]` fixes a property's key, whatever the naming policy. Without it, renaming the C# property changes the key, and files written before the rename lose that value on reading ([C2](#c2), [C3](#c3)).

- <a id="c11"></a>**C11.** A type used only for the file, a data transfer object (DTO), separates the file format from the domain model. A mapping converts between the two, so a refactoring of the domain model changes the mapping, not the file. The format attributes, such as `[JsonPropertyName]` and `[JsonRequired]`, belong on the DTO.

## Explanation

### Writing and reading

Everything starts with two static methods on `JsonSerializer`. A made-up `Recipe` type serves as the example:

```csharp
public enum Diet { None, Vegan }

public class Recipe
{
    public string Name { get; set; } = "";
    public int Servings { get; set; }
    public Diet Diet { get; set; }

    [JsonIgnore]
    public string CachedHtml { get; set; } = "";
}

var recipe = new Recipe { Name = "Pancakes", Servings = 4, Diet = Diet.Vegan };
string json = JsonSerializer.Serialize(recipe);
Recipe? back = JsonSerializer.Deserialize<Recipe>(json);
```

`json` holds one line:

```text
{"Name":"Pancakes","Servings":4,"Diet":1}
```

Reading it:

- The keys are the property names as written in C# ([C2](#c2)).
- `CachedHtml` is missing because of `[JsonIgnore]` ([C1](#c1)).
- `Diet` is `1`, the enum's number, not `"Vegan"` ([C6](#c6)).
- `Deserialize` returns `null` for the JSON text `null`, so its result is nullable.

There are also overloads for streams (`SerializeAsync` to a `Stream`) and for UTF-8 bytes. For JSON whose shape you don't know in advance, `JsonNode.Parse` gives a tree you index like a dictionary: `node["Steps"]![0]!["Text"]`. That is the counterpart of Newtonsoft's `JObject`.

### Strict about syntax, quiet about content

The defaults catch two kinds of problem very differently.

**Syntax** is checked strictly ([C4](#c4)). A config file a human edits often has a comment or a trailing comma, and either one throws:

```text
JsonException: The JSON object contains a trailing comma at the end which is not supported in this mode.
```

**Content** is not checked at all ([C2](#c2), [C3](#c3)). This JSON has a lower-case key and an unknown one:

```csharp
var r = JsonSerializer.Deserialize<Recipe>("""{"name":"Soup","colour":"red"}""")!;
Console.WriteLine($"Name='{r.Name}' Servings={r.Servings}");
```

The console shows:

```text
Name='' Servings=0
```

No exception: `"name"` doesn't match `Name` case-sensitively, `"colour"` matches nothing, and `Servings` was never in the file. The object comes back filled with defaults. That makes a format change easy to miss, which is why keys are worth pinning ([C10](#c10)) and keys that must be there are worth marking `[JsonRequired]`.

This is the opposite of Newtonsoft.Json, which matches keys case-insensitively and accepts comments and trailing commas by default. Code moved from Newtonsoft to System.Text.Json can stop reading its old files without a single error.

### Options: configure once

`JsonSerializerOptions` holds every global setting. The first call with an instance inspects the type, builds its metadata and stores it in that instance ([C8](#c8)). So the instance belongs in a `static readonly` field, not in a `new` per call:

```csharp
static readonly JsonSerializerOptions Options = new()
{
    WriteIndented = true,
    PropertyNamingPolicy = JsonNamingPolicy.CamelCase,
    ReadCommentHandling = JsonCommentHandling.Skip,
    AllowTrailingCommas = true,
    Converters = { new JsonStringEnumConverter() },
};
```

Reading it:

- `PropertyNamingPolicy` turns `Servings` into `servings` when writing. For reading it is also the expected key, still case-sensitive.
- After the first `Serialize(…, Options)`, `Options.WriteIndented = false` throws `InvalidOperationException`.
- `new JsonSerializerOptions(JsonSerializerDefaults.Web)` is a shortcut for the settings of ASP.NET Core ([C5](#c5)).

### Creating objects

On reading, the serializer needs a way to build the object ([C7](#c7)). A class with a public parameterless constructor and public setters is the simple case. Immutable types work too: an `init` setter counts as a setter, and a positional record is built through its constructor.

```csharp
public record Ingredient(string Name, int Grams);

var egg = JsonSerializer.Deserialize<Ingredient>("""{"Name":"Egg"}""");
```

`egg` is `Ingredient { Name = Egg, Grams = 0 }`: the missing `Grams` became `0`, again without an error.

A property with a `private set` is the trap: it is written, but on reading it silently stays at its default unless it carries `[JsonInclude]`.

### Base types and subtypes

The serializer looks at the declared type, not at the object ([C9](#c9)). This keeps it from writing more than the API promised, but it surprises anyone who stores a list of shapes:

```csharp
public class Shape  { public string? Name { get; set; } }
public class Circle : Shape { public double Radius { get; set; } }

Shape s = new Circle { Radius = 2 };
Console.WriteLine(JsonSerializer.Serialize(s));
Console.WriteLine(JsonSerializer.Serialize<object>(s));
```

The console shows:

```text
{"Name":null}
{"Radius":2,"Name":null}
```

The first line lost `Radius`. The second kept it, but reading it back can't know it was a circle. For a round trip, `Shape` lists its subtypes: `[JsonDerivedType(typeof(Circle), "circle")]`. Then the output starts with `"$type":"circle"` and `Deserialize<Shape>` returns a `Circle`.

### A type of its own for the file

All the attributes and traps above appear when the serializer meets a type written for something else: a domain class with private setters, cached properties and a class hierarchy. The cleaner way is a type that exists only to be serialized, a **data transfer object** (DTO), and a mapping between it and the domain model ([C11](#c11)). It plays the role for the file that a ViewModel plays for a view: a type shaped for one consumer.

The domain model below keeps its invariants: `Title` can't change, steps are added through a method. The file type is a flat record with public `init` properties, the easy case for the serializer.

```csharp
// Domain model: free to change, no serializer attributes.
public class Recipe
{
    private readonly List<string> _steps = new();

    public Recipe(string title, int portions) { Title = title; Portions = portions; }

    public string Title { get; }
    public int Portions { get; private set; }
    public IReadOnlyList<string> Steps => _steps;

    public void AddStep(string text) => _steps.Add(text);
}

// File type: the format, nothing else.
public record RecipeFileV1
{
    [JsonPropertyName("name")]
    [JsonRequired]
    public string Name { get; init; } = "";

    [JsonPropertyName("servings")]
    public int Servings { get; init; }

    [JsonPropertyName("steps")]
    public List<string> Steps { get; init; } = new();

    public static RecipeFileV1 From(Recipe r) =>
        new() { Name = r.Title, Servings = r.Portions, Steps = r.Steps.ToList() };

    public Recipe ToRecipe()
    {
        var r = new Recipe(Name, Servings);
        foreach (var step in Steps) r.AddStep(step);
        return r;
    }
}
```

`JsonSerializer.Serialize(RecipeFileV1.From(recipe))` writes `{"name":"Pancakes","servings":4,"steps":["Mix"]}`.

Reading it:

- The C# names differ already: `Title` in the domain, `"name"` in the file. Only the mapping knows both.
- Renaming `Portions` or splitting `Recipe` into two classes touches `From` and `ToRecipe`, never the file.
- The DTO still carries the format attributes. It *is* the format, and a solution-wide rename can still reach its properties ([C10](#c10)).
- The `V1` in the name leaves room for a `RecipeFileV2` when the format changes, one type per step of a [migration chain](../data/versioned-file-formats.md).

The price is a second type and the mapping code. For a small settings object that already has the file's shape, that can be more ceremony than it is worth. For a domain model that keeps changing, it pays off.

### Pinning the format

A file's keys are its format. With `[JsonPropertyName]` on each property ([C10](#c10)), a developer can rename `Servings` to `PortionCount` in C# and every file written before still loads. Without it, the rename silently changes the key, and old files load with `0`.

A pinned format is best checked by a **golden sample file written by hand**: a JSON file in the test project, typed from the format's description rather than recorded from the program's output. A test loads it and checks the values. A recorded file only shows that nothing has changed since recording ([C2 of golden results](../testing/golden-results-and-dependency-updates.md#c2)). A hand-written one is independent evidence of what the format should be ([C6 there](../testing/golden-results-and-dependency-updates.md#c6)). How a format then evolves between releases is the topic of [versioned file formats](../data/versioned-file-formats.md).

Everything above uses reflection at run time. [Source generation](system-text-json-source-generation.md) moves that work to build time.

## Good habits

- Serialize a DTO made for the file, not the domain model, once the domain model is more than a bag of properties ([C11](#c11); Microsoft Learn, "Create Data Transfer Objects (DTOs)").

- Keep one `static readonly JsonSerializerOptions` per format and pass it to every call ([C8](#c8); Microsoft Learn, "Reuse JsonSerializerOptions instances").

- Put `[JsonPropertyName]` on every property of a type that is stored in a file ([C10](#c10)).

- Mark keys that must be present with `[JsonRequired]` ([C3](#c3)).

- Write enums as names with `JsonStringEnumConverter` in stored files, so reordering the enum doesn't change their meaning ([C6](#c6)).

## Pitfalls

- **A key in the wrong case** is skipped, and the property keeps its default. Nothing throws ([C2](#c2)).

- **Enums as numbers:** inserting a member in the middle of the enum shifts every later value. Files written before now mean something else ([C6](#c6)).

- **`private set`** is skipped on reading without `[JsonInclude]` ([C7](#c7)).

- **A `new JsonSerializerOptions` in every call** throws away the metadata cache each time ([C8](#c8)).

- **Changing options after use** throws `InvalidOperationException` ([C8](#c8)).

- **A subtype in a base-typed variable or list** loses its own properties ([C9](#c9)).

- **Coming from Newtonsoft.Json:** case-insensitive matching, comments and trailing commas are no longer accepted by default ([C2](#c2), [C4](#c4)).

## Exercises

1. **Predict.** `Recipe` has `public int Servings { get; set; }`. What does `JsonSerializer.Deserialize<Recipe>("""{"servings":"4"}""")` return, with default options, and with `JsonSerializerDefaults.Web`?

   <details><summary>Solution</summary>

   With default options, a `Recipe` with `Servings = 0` and no error: `"servings"` doesn't match `Servings` case-sensitively, so the key is skipped ([C2](#c2)) and the property keeps its default ([C3](#c3)). The quoted number is never looked at. With the web defaults, the match is case-insensitive and numbers in quotes are allowed ([C5](#c5)), so `Servings` is `4`.

   </details>

2. **Explain.** A list of `Shape` objects is saved and loaded again. All circles come back as plain shapes without a radius. Why, and what fixes it?

   <details><summary>Solution</summary>

   The list's element type is `Shape`, so each element is written with `Shape`'s properties only ([C9](#c9)). `[JsonDerivedType(typeof(Circle), "circle")]` on `Shape` writes a `"$type"` discriminator and reads it back as a `Circle`.

   </details>

## Sources

- Microsoft Learn: [How to serialize JSON in C#](https://learn.microsoft.com/en-us/dotnet/standard/serialization/system-text-json/how-to) and [How to deserialize JSON in C#](https://learn.microsoft.com/en-us/dotnet/standard/serialization/system-text-json/deserialization).
- Microsoft Learn: [How to customize property names and values with System.Text.Json](https://learn.microsoft.com/en-us/dotnet/standard/serialization/system-text-json/customize-properties): naming policies, `[JsonPropertyName]`, enums as strings.
- Microsoft Learn: [How to instantiate JsonSerializerOptions with System.Text.Json](https://learn.microsoft.com/en-us/dotnet/standard/serialization/system-text-json/configure-options): web defaults, reusing instances.
- Microsoft Learn: [How to allow some kinds of invalid JSON with System.Text.Json](https://learn.microsoft.com/en-us/dotnet/standard/serialization/system-text-json/invalid-json).
- Microsoft Learn: [Require properties for deserialization](https://learn.microsoft.com/en-us/dotnet/standard/serialization/system-text-json/required-properties).
- Microsoft Learn: [Use immutable types and properties](https://learn.microsoft.com/en-us/dotnet/standard/serialization/system-text-json/immutability): constructors, records, `[JsonInclude]` on private setters.
- Microsoft Learn: [How to serialize properties of derived classes with System.Text.Json](https://learn.microsoft.com/en-us/dotnet/standard/serialization/system-text-json/polymorphism).
- Microsoft Learn: [Create Data Transfer Objects (DTOs)](https://learn.microsoft.com/en-us/aspnet/web-api/overview/data/using-web-api-with-entity-framework/part-5): why a type of its own decouples a service from its storage. Written for ASP.NET Web API, but the reasons carry over to files.
- Martin Fowler, [Data Transfer Object](https://martinfowler.com/eaaCatalog/dataTransferObject.html), from *Patterns of Enterprise Application Architecture*: where the term comes from. Fowler's DTO carries data between processes; the file use is a later extension of the name.
- Microsoft Learn: [Migrate from Newtonsoft.Json to System.Text.Json](https://learn.microsoft.com/en-us/dotnet/standard/serialization/system-text-json/migrate-from-newtonsoft): differences in default behaviour.
- Claude session at work, 2026-11-30.
