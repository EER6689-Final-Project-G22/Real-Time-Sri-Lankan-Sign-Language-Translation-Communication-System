import 'package:flutter/foundation.dart';

import 'sign_data.dart';

/// App-wide user settings.
/// persist with shared_preferences (or similar) so they survive restarts.
class AppSettings extends ChangeNotifier {
  AppSettings._();
  static final AppSettings instance = AppSettings._();

  AppLanguage _language = AppLanguage.english;
  bool _speakTranslatedText = true;
  bool _largeText = false;

  AppLanguage get language => _language;
  bool get speakTranslatedText => _speakTranslatedText;
  bool get largeText => _largeText;

  set language(AppLanguage value) {
    _language = value;
    notifyListeners();
  }

  set speakTranslatedText(bool value) {
    _speakTranslatedText = value;
    notifyListeners();
  }

  set largeText(bool value) {
    _largeText = value;
    notifyListeners();
  }
}
