import 'package:flutter/material.dart';

import '../core/app_theme.dart';
import '../data/app_settings.dart';
import '../data/sign_data.dart';
import '../widgets/app_card.dart';
import '../widgets/page_scaffold.dart';
import 'permissions_screen.dart';

class SettingsScreen extends StatelessWidget {
  const SettingsScreen({super.key});

  Future<void> _chooseLanguage(BuildContext context) async {
    final picked = await showModalBottomSheet<AppLanguage>(
      context: context,
      backgroundColor: Colors.white,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(28)),
      ),
      builder: (sheetContext) => SafeArea(
        child: Padding(
          padding: const EdgeInsets.fromLTRB(25, 20, 25, 12),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text('Preferred language', style: AppText.bold(21)),
              const SizedBox(height: 8),
              for (final language in AppLanguage.values)
                ListTile(
                  contentPadding: EdgeInsets.zero,
                  title: Text(language.label, style: AppText.bold(16)),
                  trailing: language == AppSettings.instance.language
                      ? const Icon(Icons.check, color: AppColors.primary)
                      : null,
                  onTap: () => Navigator.of(sheetContext).pop(language),
                ),
            ],
          ),
        ),
      ),
    );
    if (picked != null) AppSettings.instance.language = picked;
  }

  @override
  Widget build(BuildContext context) {
    return PageScaffold(
      title: 'Settings',
      subtitle: 'Make communication work for you.',
      children: [
        const SizedBox(height: 10),
        Text('LANGUAGE & ACCESSIBILITY', style: AppText.sectionLabel(11)),
        const SizedBox(height: 14),
        ListenableBuilder(
          listenable: AppSettings.instance,
          builder: (context, _) {
            final settings = AppSettings.instance;
            return AppCard(
              radius: 24,
              padding: const EdgeInsets.fromLTRB(19, 16, 15, 16),
              child: Column(
                children: [
                  InkWell(
                    onTap: () => _chooseLanguage(context),
                    child: Padding(
                      padding: const EdgeInsets.symmetric(vertical: 4),
                      child: Row(
                        children: [
                          Expanded(
                            child: Text(
                              'Preferred language',
                              style: AppText.bold(15),
                            ),
                          ),
                          Text(
                            '${settings.language.label} ›',
                            style: AppText.regular(12, AppColors.primary),
                          ),
                          const SizedBox(width: 4),
                        ],
                      ),
                    ),
                  ),
                  const Divider(height: 28, color: AppColors.border),
                  _SwitchRow(
                    title: 'Speak translated text',
                    subtitle: 'When a supported voice is available',
                    value: settings.speakTranslatedText,
                    onChanged: (v) => settings.speakTranslatedText = v,
                  ),
                  const Divider(height: 28, color: AppColors.border),
                  _SwitchRow(
                    title: 'Large text',
                    value: settings.largeText,
                    onChanged: (v) => settings.largeText = v,
                  ),
                ],
              ),
            );
          },
        ),
        const SizedBox(height: 28),
        Text('OFFLINE RESOURCES', style: AppText.sectionLabel(11)),
        const SizedBox(height: 14),
        AppCard(
          radius: 24,
          padding: const EdgeInsets.fromLTRB(19, 20, 19, 18),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  const Icon(Icons.check, color: AppColors.teal, size: 24),
                  const SizedBox(width: 12),
                  Text('Core resources are ready', style: AppText.bold(15)),
                ],
              ),
              const SizedBox(height: 14),
              Text(
                'Model, dictionary and sign assets installed.',
                style: AppText.regular(11),
              ),
              const SizedBox(height: 26),
              Row(
                children: [
                  Expanded(
                    child: Text('Last checked: today', style: AppText.regular(11)),
                  ),
                  InkWell(
                    onTap: () {
                      // TODO: check for model / dictionary / asset updates.
                      ScaffoldMessenger.of(context)
                        ..hideCurrentSnackBar()
                        ..showSnackBar(
                          const SnackBar(
                            content: Text('Update check is not connected yet.'),
                          ),
                        );
                    },
                    child: Padding(
                      padding: const EdgeInsets.symmetric(vertical: 4),
                      child: Text(
                        'Check updates',
                        style: AppText.bold(11, AppColors.primary),
                      ),
                    ),
                  ),
                ],
              ),
            ],
          ),
        ),
        const SizedBox(height: 16),
        AppCard(
          radius: 24,
          padding: const EdgeInsets.symmetric(horizontal: 17, vertical: 22),
          // Opened above the tab bar, like the intro screen in the design.
          onTap: () => Navigator.of(context, rootNavigator: true).push(
            MaterialPageRoute<void>(builder: (_) => const PermissionsScreen()),
          ),
          child: Row(
            children: [
              const Icon(Icons.shield_outlined, color: AppColors.primary, size: 25),
              const SizedBox(width: 18),
              Expanded(
                child: Text('Permissions & consent', style: AppText.bold(15)),
              ),
              const Icon(Icons.arrow_forward, color: AppColors.primary, size: 22),
            ],
          ),
        ),
        const SizedBox(height: 22),
        Text(
          'Updates need internet. Existing resources\nremain available if an update fails.',
          style: AppText.regular(12).copyWith(height: 1.5),
        ),
      ],
    );
  }
}

class _SwitchRow extends StatelessWidget {
  const _SwitchRow({
    required this.title,
    required this.value,
    required this.onChanged,
    this.subtitle,
  });

  final String title;
  final String? subtitle;
  final bool value;
  final ValueChanged<bool> onChanged;

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        Expanded(
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(title, style: AppText.bold(15)),
              if (subtitle != null) ...[
                const SizedBox(height: 4),
                Text(subtitle!, style: AppText.regular(10)),
              ],
            ],
          ),
        ),
        Switch(
          value: value,
          onChanged: onChanged,
          thumbColor: const WidgetStatePropertyAll(Colors.white),
          trackColor: WidgetStateProperty.resolveWith(
            (states) => states.contains(WidgetState.selected)
                ? AppColors.primary
                : AppColors.switchOff,
          ),
          trackOutlineColor: const WidgetStatePropertyAll(Colors.transparent),
        ),
      ],
    );
  }
}
