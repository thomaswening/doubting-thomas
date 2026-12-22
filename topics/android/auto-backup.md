---
title: Android's automatic backup
area: android
created: 2026-12-19
updated: 2026-12-19
prerequisites: []
related: [windows/app-data-folders, data/versioned-file-formats]
projects: [abendkasse]
tags: [android, auto-backup, backup, restore, device-transfer, data-extraction-rules, full-backup-content, bmgr, sqlite, wal]
---

# Android's automatic backup

## TL;DR

- Android copies an app's private files to the user's Google account about once a day, without any code in the app. This is **Auto Backup**. Apps that target Android 6.0 (API level 23) or later take part by default.

- Android puts the files back when the app is **installed again**: from the Play Store, while a new phone is set up, or with `adb install`. This happens after the install and before the app can first be opened.

- Two XML **rules files**, named in the app's manifest, say which files are copied. One serves Android 11 and lower. The other serves Android 12 and later and has two sections: backup to the cloud, and transfer from phone to phone.

- As soon as a rules file **includes** one file, only the included files are copied. Naming exactly the files you want is the safest way to keep the rest out.

- The app has no say in **when** a backup runs. If the user must be able to move their data at a time they choose, the app needs an export file as well.

## Key claims

- <a id="c1"></a>**C1.** An app that targets Android 6.0 (API level 23) or later takes part in Auto Backup by default. The manifest attribute `android:allowBackup="false"` turns the backup to the cloud off.

- <a id="c2"></a>**C2.** Auto Backup stores the app's files in the user's Google Drive, in space that does not count against the user's storage quota. Each app may store at most 25 MB. Above that limit, the app's data is not backed up to the cloud. Only the most recent backup is kept.

- <a id="c3"></a>**C3.** A backup runs only when the user has turned backup on, at least 24 hours have passed since the last one, the device is idle and it is on Wi-Fi (unless the user allowed backups over mobile data). The app cannot choose the moment.

- <a id="c4"></a>**C4.** A restore happens when the app is installed: from the Play Store, during the setup of a new device, or with `adb install`. It runs after the package is installed and before the user can open the app. By default Android does not restore a backup made by a newer version of the app than the one installed (`android:restoreAnyVersion` is `false`).

- <a id="c5"></a>**C5.** Without rules, Auto Backup copies the app's shared preferences, its files folder (`getFilesDir()` and `getDir()`), its databases (`getDatabasePath()`) and its folder on external storage (`getExternalFilesDir()`). It never copies the cache folders (`getCacheDir()`, `getCodeCacheDir()`) or the no-backup folder (`getNoBackupFilesDir()`).

- <a id="c6"></a>**C6.** If a rules file contains an `<include>` element, Android copies only the files that are included and nothing by default. An `<exclude>` wins over an `<include>` of the same file.

- <a id="c7"></a>**C7.** Devices with Android 11 or lower read the rules named by `android:fullBackupContent`. Devices with Android 12 or later read the rules named by `android:dataExtractionRules`, if the app targets API level 31 or later. That file has a `<cloud-backup>` section and a `<device-transfer>` section. Such an app still needs the older file for devices with Android 11 or lower.

- <a id="c8"></a>**C8.** On Android 9 or later, the backup is end-to-end encrypted with the device's PIN, pattern or password, if the user has set a screen lock.

- <a id="c9"></a>**C9.** `adb shell bmgr backupnow <package>` starts a backup of one app at once. Uninstalling the app and installing it again then tests the restore.

## Explanation

### Where an app keeps its data

Every Android app has a private folder on the phone, under `/data/data/<package>/`. Only the app itself can read it. It is the counterpart of a user's `%LocalAppData%\<App>` on Windows (see [application data folders](../windows/app-data-folders.md)), with one difference: on Android, every app is its own user, so no other app can look in. The folder has standard subfolders, each with a method that returns its path: `files/` for ordinary files, `databases/` for SQLite databases, `shared_prefs/` for small settings files, `cache/` for data that can be rebuilt.

When the app is uninstalled, Android deletes the folder. So without a backup, uninstalling and reinstalling an app, or moving to a new phone, loses everything.

### What Auto Backup does

Auto Backup closes that gap without any code in the app. The closest picture from Windows: OneDrive backing up a few chosen folders of `%LocalAppData%`, run by the operating system and not by the program. Apps that target API level 23 or later take part by default ([C1](#c1)).

```mermaid
flowchart TD
  start(["about once a day"]) --> cond{"backup on, 24 h since the last one,<br/>idle, on Wi-Fi?"}
  cond -- "no" --> start
  cond -- "yes" --> rules["Android reads the app's rules file"]
  rules --> size{"chosen files<br/>≤ 25 MB?"}
  size -- "no" --> skip["no cloud backup"]
  size -- "yes" --> upload[("Google account:<br/>latest backup only")]
  upload -. "app installed again,<br/>before first start" .-> restore["files put back into<br/>the app's private folder"]
```

The backup lands in the user's Google Drive, in space the user does not see and that does not count against their quota. It is limited to 25 MB per app. Only the newest copy is kept ([C2](#c2)). On Android 9 or later it is encrypted with the screen lock, so Google cannot read it ([C8](#c8)).

A backup runs only when several conditions hold at once ([C3](#c3)). In practice that is about once a day, at night. The app has no button for "back up now". That matters for the user: a phone that breaks today may have yesterday's data in the backup, or none at all, if the user never turned backup on. An app whose data must move at a time the user chooses also offers an export file, which the user saves and imports themselves.

The restore runs at install time, before the app first starts ([C4](#c4)). So the app finds its files already in place on its first start. It cannot tell a restored install from an old one. An app with a first-start setup therefore checks for its data, not for "first launch".

### Choosing the files: the rules files

Without rules, Android copies nearly the whole private folder ([C5](#c5)). That is often too much. Files that can be rebuilt waste the 25 MB. Files that only make sense on this phone (a device token, for example) break the app on another one. A rules file in the app's `res/xml/` folder narrows the choice.

There are two formats, because Android 12 changed the format ([C7](#c7)):

| Device runs | Manifest attribute | Root element | Sections |
|---|---|---|---|
| Android 11 or lower | `android:fullBackupContent` | `<full-backup-content>` | one list, for backup and transfer alike |
| Android 12 or later (app targets API 31+) | `android:dataExtractionRules` | `<data-extraction-rules>` | `<cloud-backup>` and `<device-transfer>` |

The second format lets an app copy more from phone to phone (by cable or Wi-Fi, during the setup of a new phone) than to the cloud. An app that supports Android 11 and lower ships both files.

Each rule names a `domain` and a `path` inside it. The domain is one of the standard folders: `file` for `files/`, `database` for `databases/`, `sharedpref` for `shared_prefs/`. As soon as one `<include>` appears, everything not included is left out ([C6](#c6)). This rules file for Android 12 and later keeps one database and one settings file, for both the cloud and a new phone:

```xml
<data-extraction-rules>
    <cloud-backup>
        <include domain="database" path="notes.db" />
        <include domain="file" path="datastore/settings.preferences_pb" />
    </cloud-backup>

    <device-transfer>
        <include domain="database" path="notes.db" />
        <include domain="file" path="datastore/settings.preferences_pb" />
    </device-transfer>
</data-extraction-rules>
```

Reading it:

- `domain="database"` means the `databases/` folder, `domain="file"` the `files/` folder.
- Everything else in the private folder stays on the phone, including any other file in `files/`, because there is an `<include>`.
- The manifest names this file with `android:dataExtractionRules="@xml/data_extraction_rules"`. The older format holds the same two `<include>` lines inside `<full-backup-content>`.

Including is safer than excluding when some files must never leave the phone. A list of exclusions misses a file someone adds later. A list of inclusions never copies it.

### Testing a backup

Waiting a day for a backup makes testing slow. The `bmgr` tool on the device forces one ([C9](#c9)):

```text
adb shell bmgr enable true
adb shell bmgr backupnow com.example.notes
adb uninstall com.example.notes
adb install app-debug.apk
```

Reading it:

- `bmgr enable true` turns backup on, if it is off on a test device.
- `backupnow` prints `Package com.example.notes with result: Success` when the backup worked.
- After the install, the app's private folder holds the backed-up files again, before the app is opened.

On an emulator without a Google account, `adb shell bmgr transport com.android.localtransport/.LocalTransport` first switches to a transport that stores the backup on the device itself. The test then needs no account.

## Pitfalls

- **A database in WAL mode loses its latest changes.** SQLite's write-ahead log (WAL) mode, the default of Android's database library Room, first writes changes into a second file, `notes.db-wal`, and copies them into `notes.db` later. A rules file that includes only `notes.db` then backs up an older state. Either include the `-wal` file too, or switch the database to a journal mode that writes into the main file at once (such as `TRUNCATE`).

- **"I set `allowBackup="false"`, so nothing leaves the phone."** Not quite. For apps that target Android 12 or later, the documentation warns that on some manufacturers' devices the transfer to a new phone cannot be turned off this way. Data that must never leave the phone also needs to be left out in the `<device-transfer>` rules.

- **Adding an `<include>` drops everything else** ([C6](#c6)). A rules file meant to add one file to the defaults instead backs up only that file.

- **Treating the backup as a user feature.** The user cannot see the backup, start it or pick an older one ([C2](#c2), [C3](#c3)). It is a safety net, not a way to move data on demand.

- **A restored backup from a newer app version is skipped.** After a downgrade, the data does not come back by default ([C4](#c4)). This is the same problem as a newer file format meeting an older program (see [versioned file formats](../data/versioned-file-formats.md)).

## Exercises

1. **Predict.** An app has no rules files and targets API level 34. It keeps a 2 MB database, 30 MB of downloaded pictures in `files/pictures/` and thumbnails in `cache/`. What does Auto Backup store?

   <details><summary>Solution</summary>

   Nothing. Without rules, it would copy the database and `files/` but not `cache/` ([C5](#c5)). Together that is 32 MB, above the 25 MB limit, so the app's data is not backed up to the cloud at all ([C2](#c2)). A rules file that includes only the database fixes it ([C6](#c6)).

   </details>

2. **Explain.** A user uninstalls an app on Monday evening and installs it again on Tuesday. The app opens empty, although backup is on. Give two possible reasons.

   <details><summary>Solution</summary>

   No backup had run yet, because its conditions (24 hours since the last one, idle, Wi-Fi) were not met since the data was entered ([C3](#c3)). Or the installed version is older than the one that made the backup, so the restore was skipped ([C4](#c4)). A third: the data is in a file the rules leave out ([C6](#c6)).

   </details>

## Sources

- Android Developers: [Back up user data with Auto Backup](https://developer.android.com/identity/data/autobackup) (what is copied, schedule, limits, rules syntax, encryption).
- Android Developers: [Test backup and restore](https://developer.android.com/identity/data/testingbackup) (`bmgr`).
- Android Developers: [Behavior changes: apps targeting Android 12](https://developer.android.com/about/versions/12/behavior-changes-12#backup-restore) (the new rules format).
- Android Developers: [`<application>` element](https://developer.android.com/guide/topics/manifest/application-element) (`allowBackup`, `restoreAnyVersion`).
- SQLite: [Write-Ahead Logging](https://www.sqlite.org/wal.html) (the `-wal` file).
- Where it came up: [abendkasse PR 27](https://github.com/thomaswening/abendkasse/pull/27), slice 2.3 (backup, export, delete), which includes only the database and the profile and switches the database to `TRUNCATE`. Checked on an emulator with the local transport, 19 December 2026.
