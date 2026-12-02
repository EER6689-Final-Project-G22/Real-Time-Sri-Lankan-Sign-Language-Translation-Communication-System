# SignBridge – Flutter UI

Flutter implementation of the **SLSL Mobile UI** Figma file (10 screens) for the
Real Time Sri Lankan Sign Language Translation project.

## Run it

This folder contains `lib/` and `pubspec.yaml` only. Generate the platform
folders, then run:

```bash
cd signbridge
flutter create --project-name signbridge --platforms=android,ios .
flutter pub get
flutter run
```

Requires Flutter 3.22+ (Dart 3.3+).

## Screens (Figma → file)

| Figma frame            | File                                      |
| ---------------------- | ----------------------------------------- |
| 01 Home                | `screens/home_screen.dart`                |
| 02 Live translation    | `screens/sign_to_text_screen.dart`        |
| 06 Uncertain result    | `screens/sign_to_text_screen.dart` (state) |
| 03 Text to sign        | `screens/text_to_sign_screen.dart`        |
| 07 Voice input         | `screens/text_to_sign_screen.dart` (mode) |
| 04 Dictionary          | `screens/dictionary_screen.dart`          |
| 08 Sign detail         | `screens/sign_detail_screen.dart`         |
| 05 Message builder     | `screens/message_builder_screen.dart`     |
| 09 Permissions         | `screens/permissions_screen.dart`         |
| 10 Settings            | `screens/settings_screen.dart`            |

## Structure

```
lib/
  main.dart                 app entry, first-run privacy screen, large-text scaling
  core/app_theme.dart       colors + Inter text styles from Figma
  data/sign_data.dart       Sign model, sample vocabulary, message sequence
  data/app_settings.dart    language / speech / large-text settings
  navigation/app_shell.dart bottom nav with one navigator per tab
  widgets/                  shared cards, buttons, language selector, previews
  screens/                  one file per screen
```

## Where to plug in the real features

- **Camera + recognition:** `widgets/camera_preview_placeholder.dart` and
  `screens/sign_to_text_screen.dart` (`_recognized`, `_uncertain`). Use the
  `camera` package, MediaPipe landmarks and TFLite; show the uncertain state
  when confidence is below your threshold.
- **Speech to text / text to speech:** `screens/text_to_sign_screen.dart`
  (`_recognizedWords`, `_listening`), speaker button in `sign_to_text_screen.dart`.
- **Sign video playback:** `widgets/sign_video_card.dart` (`onPlay`) and the
  sequence player in `message_builder_screen.dart`.
- **Vocabulary:** `data/sign_data.dart` is sample data. Replace it with the
  practitioner-validated dictionary (JSON / SQLite).
- **Persistence:** settings and the "privacy screen shown" flag are in memory
  only; add `shared_preferences` or similar.
- **Permissions:** request camera / microphone when the feature is first used
  (`permission_handler`).

## Notes

- Icons use Material Icons instead of the exported Figma icon SVGs.
- Fonts load through `google_fonts` (Inter); bundle the font files for fully
  offline use.
- Demo values (e.g. "Water") mirror the Figma frames and are marked in code.
