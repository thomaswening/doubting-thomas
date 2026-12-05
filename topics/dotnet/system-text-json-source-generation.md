---
title: System.Text.Json source generation
area: dotnet
created: 2026-11-30
updated: 2026-11-30
prerequisites: [dotnet/system-text-json]
related: [testing/golden-results-and-dependency-updates]
projects: []
tags: [system-text-json, json, source-generators, reflection, trimming, native-aot, obfuscation, serialization]
---

# System.Text.Json source generation

## TL;DR

- Without help, `JsonSerializer.Serialize(x)` uses **reflection** at run time: it inspects the type's properties the first time it meets the type, then builds and caches its serializer.

- With a **context**, `[JsonSerializable(typeof(Recipe))]` on a `partial class RecipeJsonContext : JsonSerializerContext`, a source generator writes that serializer as C# **at build time**. You call it with `RecipeJsonContext.Default.Recipe`.

- The generated code calls each property directly. That saves start-up work and lets trimmers, Native AOT and obfuscators see every member it uses.

- `[JsonSourceGenerationOptions]` fixes the options on the context, at build time.

- The trap: an overload without the context still compiles and **silently uses reflection**, with default options.

## Key claims

- <a id="c1"></a>**C1.** `JsonSerializer.Serialize(value)` without a context or a configured `TypeInfoResolver` is reflection-based. The first time it meets a type, it inspects that type's properties and constructors through reflection at run time, then caches the result.

- <a id="c2"></a>**C2.** `[JsonSerializable(typeof(T))]` on a class that derives from `JsonSerializerContext` makes the System.Text.Json source generator write the metadata and serialization code for `T` at build time. The class must be `partial`, because the generator adds the other half. It exposes a `JsonTypeInfo<T>` property named after the type, reached through the static `Default` instance: `RecipeJsonContext.Default.Recipe`.

- <a id="c3"></a>**C3.** A context class that is not `partial` gets the warning SYSLIB1032, and the generator writes nothing. The build then fails with CS0534, because the context's abstract members stay unimplemented.

- <a id="c4"></a>**C4.** Generated code reads and writes each property through direct calls. A trimmer, the Native AOT compiler or an obfuscator that removes members it cannot see being used therefore keeps them. Under reflection, a member used only through reflection looks unused and may be removed.

- <a id="c5"></a>**C5.** `[JsonSourceGenerationOptions]` on the context sets the options at build time, for example `WriteIndented`, `ReadCommentHandling = JsonCommentHandling.Skip` and `AllowTrailingCommas`. They apply to every call made through that context. A call without the context does not see them.

- <a id="c6"></a>**C6.** A call to an overload without the context compiles and falls back to reflection. It fails only if reflection is switched off: with the MSBuild property `JsonSerializerIsReflectionEnabledByDefault` set to `false`, it throws `InvalidOperationException`. If the property is not set, reflection is on, except in a project with `PublishTrimmed` enabled.

- <a id="c7"></a>**C7.** The generator only knows the types it can reach statically from the `[JsonSerializable]` roots. A value whose declared type is `object` (or a base class) and whose run-time type is not registered throws `NotSupportedException` at run time. Registering that type with its own `[JsonSerializable]` fixes it.

- <a id="c8"></a>**C8.** Generated code can only call what it can see. In .NET 10 and earlier, a property with `[JsonInclude]` and a private setter gets the warning SYSLIB1038, and using it through the context throws `InvalidOperationException`. Reflection handles the same property without complaint.

## Explanation

### Two ways to find the properties

A serializer has to know which properties a type has, how to read them and how to set them. [System.Text.Json](system-text-json.md) can learn that in two ways.

**Reflection** ([C1](#c1)) learns it at run time. The first call for a type walks its properties through `System.Reflection`, builds delegates to read and write them, and caches the result in the options instance. This is what happens by default, and it is why the first serialization of a type is noticeably slower than the second.

**Source generation** ([C2](#c2)) learns it at build time. A source generator is a compiler plug-in that reads your code while it compiles and adds more C# to the same compilation. You know the idea from WPF: the XAML compiler turns `MainWindow.xaml` into a generated `MainWindow.g.cs` with `InitializeComponent()`, and that is why your `MainWindow` class must be `partial`. A JSON context works the same way: you write one half of the class, the generator writes the other.

The context for a made-up `Recipe` type: one attribute per type you serialize, and the options for all of them.

```csharp
public class Recipe
{
    [JsonPropertyName("name")]
    public string Name { get; set; } = "";

    [JsonPropertyName("servings")]
    public int Servings { get; set; }
}

[JsonSourceGenerationOptions(
    WriteIndented = true,
    ReadCommentHandling = JsonCommentHandling.Skip,
    AllowTrailingCommas = true)]
[JsonSerializable(typeof(Recipe))]
internal partial class RecipeJsonContext : JsonSerializerContext { }
```

Reading it:

- `partial` is required ([C3](#c3)). Without it, the build fails.
- The generator adds `RecipeJsonContext.Default`, a ready-made instance, and on it a property `Recipe` of type `JsonTypeInfo<Recipe>`. `JsonTypeInfo<T>` is the generated description of how to read and write a `T`.
- The options attribute replaces the `static readonly JsonSerializerOptions` field of the reflection world ([C5](#c5)).

Every call passes that `JsonTypeInfo<Recipe>`:

```csharp
var recipe = new Recipe { Name = "Pancakes", Servings = 4 };
string json = JsonSerializer.Serialize(recipe, RecipeJsonContext.Default.Recipe);
Recipe? back = JsonSerializer.Deserialize(json, RecipeJsonContext.Default.Recipe);
```

The console shows the indented JSON:

```text
{
  "name": "Pancakes",
  "servings": 4
}
```

The flowchart shows which path a call takes.

```mermaid
flowchart TD
    A["JsonSerializer.Serialize(...)"] --> B{"JsonTypeInfo&lt;T&gt; from a context passed?"}
    B -- yes --> C["Generated code, written at build time<br/>(context options apply)"]
    B -- no --> D{"Reflection enabled?"}
    D -- yes --> E["Reflection at run time<br/>(default options, silently)"]
    D -- no --> F["InvalidOperationException"]
```

### Why build time matters

Doing the work at build time pays off in three ways ([C4](#c4)):

- **Start-up.** No reflection walk on the first call, so the first serialization is as fast as the later ones.
- **Trimming and Native AOT.** A trimmer removes code that nothing calls. It cannot see a property that only reflection reads, so it may remove it. Native AOT can't use some reflection APIs at all, so it needs source generation.
- **Obfuscators.** An obfuscator that prunes unused members has the same blind spot as a trimmer. Generated code contains a direct call to every getter and setter, so every member it needs looks used.

The price is that the generated code is ordinary C#, bound by ordinary visibility ([C8](#c8)). Reflection can reach a private setter; generated code in another class can't.

## Pitfalls

- **Forgetting `partial`** on the context, or on a class it is nested in. SYSLIB1032 warns, and CS0534 then fails the build ([C3](#c3)).

- **Calling the overload without the context.** `JsonSerializer.Serialize(recipe)` compiles, runs through reflection and ignores the context's options: the output above comes out on one line, not indented ([C6](#c6)). Set `JsonSerializerIsReflectionEnabledByDefault` to `false` in the project to turn this into an exception.

- **Types reachable only as `object`.** A property `object? Content` holding a type that no `[JsonSerializable]` names throws `NotSupportedException` when serialized through the context ([C7](#c7)). Register every such run-time type.

- **`[JsonInclude]` on a private setter** works with reflection but throws through the context, in .NET 10 and earlier ([C8](#c8)). Don't ignore SYSLIB1038.

- **Testing only in a normal build.** A member pruned by a trimmer or obfuscator only goes missing in the processed build. A round trip (write, read back, compare) in that build is what shows that nothing the serializer needs was removed ([C4](#c4)). Whether the format itself is right is a separate check, a hand-written [golden sample file](../testing/golden-results-and-dependency-updates.md#c2).

## Sources

- Microsoft Learn: [How to use source generation in System.Text.Json](https://learn.microsoft.com/en-us/dotnet/standard/serialization/system-text-json/source-generation): contexts, `JsonSourceGenerationOptions`, `JsonSerializerIsReflectionEnabledByDefault`.
- Microsoft Learn: [Source-generation modes in System.Text.Json](https://learn.microsoft.com/en-us/dotnet/standard/serialization/system-text-json/source-generation-modes): metadata-based and serialization-optimization modes.
- Microsoft Learn: [How to choose reflection or source generation in System.Text.Json](https://learn.microsoft.com/en-us/dotnet/standard/serialization/system-text-json/reflection-vs-source-generation): start-up time, trimming and Native AOT.
- Microsoft Learn: [Use immutable types and properties](https://learn.microsoft.com/en-us/dotnet/standard/serialization/system-text-json/immutability): non-public accessors and source generation.
- Microsoft Learn: [JsonSerializerContext Class](https://learn.microsoft.com/en-us/dotnet/api/system.text.json.serialization.jsonserializercontext).
- Layomi Akinrinade, [Try the new System.Text.Json source generator](https://devblogs.microsoft.com/dotnet/try-the-new-system-text-json-source-generator/), .NET Blog, 22 July 2021.
- Claude session at work, 2026-11-30.
