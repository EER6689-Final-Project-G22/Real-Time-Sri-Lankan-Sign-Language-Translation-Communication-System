import 'package:flutter/material.dart';

import '../core/app_theme.dart';
import '../data/app_settings.dart';
import '../data/sign_data.dart';
import '../widgets/app_card.dart';
import '../widgets/buttons.dart';
import '../widgets/language_selector.dart';
import '../widgets/page_scaffold.dart';
import '../widgets/sign_video_card.dart';

class SignDetailScreen extends StatefulWidget {
  const SignDetailScreen({super.key, required this.sign});

  final Sign sign;

  @override
  State<SignDetailScreen> createState() => _SignDetailScreenState();
}

class _SignDetailScreenState extends State<SignDetailScreen> {
  AppLanguage _language = AppSettings.instance.language;

  void _snack(String message) {
    ScaffoldMessenger.of(context)
      ..hideCurrentSnackBar()
      ..showSnackBar(SnackBar(content: Text(message)));
  }

  void _play() {
    // TODO: play the practitioner-reviewed sign asset.
    _snack('Sign video playback is not connected yet.');
  }

  @override
  Widget build(BuildContext context) {
    final sign = widget.sign;
    return PageScaffold(
      title: 'Sign detail',
      subtitle: 'Explore a validated Sri Lankan sign.',
      children: [
        const SizedBox(height: 10),
        SignVideoCard(
          sign: sign,
          language: _language,
          large: true,
          onPlay: _play,
        ),
        const SizedBox(height: 14),
        Row(
          children: [
            Expanded(
              child: Text(sign.label(_language), style: AppText.bold(32)),
            ),
            Pill(
              text: sign.category,
              background: AppColors.tealSoft,
              foreground: AppColors.teal,
              padding: const EdgeInsets.symmetric(horizontal: 15, vertical: 8),
            ),
          ],
        ),
        const SizedBox(height: 14),
        Text('Choose a label language', style: AppText.regular(12)),
        const SizedBox(height: 12),
        LanguageSelector(
          selected: _language,
          showLabel: false,
          onChanged: (value) => setState(() => _language = value),
        ),
        const SizedBox(height: 22),
        PrimaryButton(
          label: 'Play sign',
          icon: Icons.play_arrow_outlined,
          onPressed: _play,
        ),
        const SizedBox(height: 15),
        Row(
          children: [
            Expanded(
              child: SecondaryButton(label: 'Repeat', onPressed: _play),
            ),
            const SizedBox(width: 14),
            Expanded(
              child: SecondaryButton(
                label: 'Add to message',
                onPressed: () {
                  MessageSequence.add(sign);
                  _snack('Added "${sign.label(_language)}" to your message.');
                },
              ),
            ),
          ],
        ),
      ],
    );
  }
}
