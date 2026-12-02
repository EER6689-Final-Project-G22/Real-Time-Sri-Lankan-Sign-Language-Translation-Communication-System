import 'package:flutter/material.dart';

import '../core/app_theme.dart';
import '../data/sign_data.dart';
import 'buttons.dart';

/// Three-way Sinhala / Tamil / English selector.
class LanguageSelector extends StatelessWidget {
  const LanguageSelector({
    super.key,
    required this.selected,
    required this.onChanged,
    this.showLabel = true,
    this.label = 'OUTPUT LANGUAGE',
  });

  final AppLanguage selected;
  final ValueChanged<AppLanguage> onChanged;
  final bool showLabel;
  final String label;

  @override
  Widget build(BuildContext context) {
    final row = Row(
      children: [
        for (var i = 0; i < AppLanguage.values.length; i++) ...[
          if (i > 0) const SizedBox(width: 8),
          Expanded(
            child: PillChoice(
              label: AppLanguage.values[i].label,
              selected: AppLanguage.values[i] == selected,
              onTap: () => onChanged(AppLanguage.values[i]),
            ),
          ),
        ],
      ],
    );

    if (!showLabel) return row;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(label, style: AppText.sectionLabel()),
        const SizedBox(height: 8),
        row,
      ],
    );
  }
}
