import 'package:flutter/foundation.dart';

enum AppLanguage {
  sinhala('Sinhala'),
  tamil('Tamil'),
  english('English');

  const AppLanguage(this.label);
  final String label;
}

/// One entry of the controlled SLSL vocabulary.
/// NOTE: the vocabulary below is sample data. Replace it with the
/// practitioner-validated vocabulary / JSON or SQLite dictionary from the
/// project plan (each sign keyed by a language-neutral id).
class Sign {
  const Sign({
    required this.id,
    required this.labels,
    required this.category,
    required this.hint,
  });

  final String id;
  final Map<AppLanguage, String> labels;
  final String category;
  final String hint;

  String label(AppLanguage language) =>
      labels[language] ?? labels[AppLanguage.english]!;
}

class SignRepository {
  SignRepository._();

  static const categories = ['All', 'Daily life', 'Food', 'Help'];

  static const water = Sign(
    id: 'water',
    labels: {
      AppLanguage.english: 'Water',
      AppLanguage.sinhala: 'වතුර',
      AppLanguage.tamil: 'தண்ணீர்',
    },
    category: 'Daily life',
    hint: 'A daily need',
  );

  static const hello = Sign(
    id: 'hello',
    labels: {
      AppLanguage.english: 'Hello',
      AppLanguage.sinhala: 'ආයුබෝවන්',
      AppLanguage.tamil: 'வணக்கம்',
    },
    category: 'Daily life',
    hint: 'Start a conversation',
  );

  static const thankYou = Sign(
    id: 'thank_you',
    labels: {
      AppLanguage.english: 'Thank you',
      AppLanguage.sinhala: 'ස්තූතියි',
      AppLanguage.tamil: 'நன்றி',
    },
    category: 'Daily life',
    hint: 'Show appreciation',
  );

  static const help = Sign(
    id: 'help',
    labels: {
      AppLanguage.english: 'Help',
      AppLanguage.sinhala: 'උදව්',
      AppLanguage.tamil: 'உதவி',
    },
    category: 'Help',
    hint: 'Ask for assistance',
  );

  static const rice = Sign(
    id: 'rice',
    labels: {
      AppLanguage.english: 'Rice',
      AppLanguage.sinhala: 'බත්',
      AppLanguage.tamil: 'சோறு',
    },
    category: 'Food',
    hint: 'A staple meal',
  );

  static const tea = Sign(
    id: 'tea',
    labels: {
      AppLanguage.english: 'Tea',
      AppLanguage.sinhala: 'තේ',
      AppLanguage.tamil: 'தேநீர்',
    },
    category: 'Food',
    hint: 'A common drink',
  );

  static const signs = <Sign>[water, hello, thankYou, help, rice, tea];

  /// Exact match of [query] against any language label (text -> sign).
  static Sign? lookup(String query) {
    final q = query.trim().toLowerCase();
    if (q.isEmpty) return null;
    for (final sign in signs) {
      for (final label in sign.labels.values) {
        if (label.toLowerCase() == q) return sign;
      }
    }
    return null;
  }

  /// Dictionary filtering by category and free-text query.
  static List<Sign> search(String query, String category) {
    final q = query.trim().toLowerCase();
    return signs.where((sign) {
      final inCategory = category == 'All' || sign.category == category;
      if (!inCategory) return false;
      if (q.isEmpty) return true;
      return sign.labels.values.any((l) => l.toLowerCase().contains(q));
    }).toList();
  }
}

class SequenceItem {
  const SequenceItem(this.id, this.sign);
  final int id;
  final Sign sign;
}

/// The sign sequence shown in the Message builder.
///
/// Starts with the three signs from the Figma design; start with an empty
/// list for production.
class MessageSequence {
  MessageSequence._();

  static int _nextId = 0;

  static final ValueNotifier<List<SequenceItem>> items =
      ValueNotifier<List<SequenceItem>>([
    SequenceItem(_nextId++, SignRepository.hello),
    SequenceItem(_nextId++, SignRepository.water),
    SequenceItem(_nextId++, SignRepository.thankYou),
  ]);

  static void add(Sign sign) {
    items.value = [...items.value, SequenceItem(_nextId++, sign)];
  }

  static void removeAt(int index) {
    final next = [...items.value]..removeAt(index);
    items.value = next;
  }

  static void reorder(int oldIndex, int newIndex) {
    final next = [...items.value];
    if (newIndex > oldIndex) newIndex -= 1;
    final moved = next.removeAt(oldIndex);
    next.insert(newIndex, moved);
    items.value = next;
  }
}
