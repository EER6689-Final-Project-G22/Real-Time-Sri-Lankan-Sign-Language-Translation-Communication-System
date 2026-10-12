import 'package:flutter/material.dart';

import '../core/app_theme.dart';
import '../data/app_settings.dart';
import '../data/sign_data.dart';
import '../navigation/app_shell.dart';
import '../widgets/app_card.dart';
import '../widgets/buttons.dart';
import '../widgets/camera_preview_placeholder.dart';
import '../widgets/language_selector.dart';
import '../widgets/page_scaffold.dart';

/// Live camera -> text/speech screen.
///
/// Both result states from the design are implemented:
///  * recognized  ("Sign recognized")
///  * uncertain   ("We are not sure yet")
///
/// TODO: drive [_recognized] / [_uncertain] from the real pipeline
/// (camera frames -> MediaPipe landmarks -> TFLite -> confidence threshold).
class SignToTextScreen extends StatefulWidget {
  const SignToTextScreen({super.key});

  @override
  State<SignToTextScreen> createState() => _SignToTextScreenState();
}

class _SignToTextScreenState extends State<SignToTextScreen> {
  AppLanguage _language = AppSettings.instance.language;
  bool _cameraOn = true;
  bool _uncertain = false;
  final Sign _recognized = SignRepository.water; // demo result

  void _snack(String message) {
    ScaffoldMessenger.of(context)
      ..hideCurrentSnackBar()
      ..showSnackBar(SnackBar(content: Text(message)));
  }

  @override
  Widget build(BuildContext context) {
    return PageScaffold(
      title: 'Sign to text',
      subtitle: 'Keep your hands visible in good lighting.',
      children: [
        LanguageSelector(
          selected: _language,
          onChanged: (value) => setState(() => _language = value),
        ),
        const SizedBox(height: 16),
        CameraPreviewPlaceholder(language: _language, isLive: _cameraOn),
        const SizedBox(height: 16),
        if (_uncertain) ...[
          const _UncertainCard(),
          const SizedBox(height: 12),
          PrimaryButton(
            label: 'Try again',
            icon: Icons.restart_alt,
            height: 52,
            onPressed: () => setState(() => _uncertain = false),
          ),
          const SizedBox(height: 4),
          TextLink(
            text: 'Choose a supported word instead',
            onTap: () =>
                ShellController.openTab(context, ShellController.dictionary),
          ),
        ] else ...[
          _RecognizedCard(
            sign: _recognized,
            language: _language,
            onSpeak: () => _snack('Text to speech is not connected yet.'),
            onShare: () => _snack('Sharing is not connected yet.'),
          ),
          const SizedBox(height: 22),
          PrimaryButton(
            label: _cameraOn ? 'Stop camera' : 'Start camera',
            onPressed: () => setState(() => _cameraOn = !_cameraOn),
          ),
          const SizedBox(height: 4),
          TextLink(
            text: 'Wrong result? Correct or try again',
            onTap: () => setState(() => _uncertain = true),
          ),
        ],
      ],
    );
  }
}

class _RecognizedCard extends StatelessWidget {
  const _RecognizedCard({
    required this.sign,
    required this.language,
    required this.onSpeak,
    required this.onShare,
  });

  final Sign sign;
  final AppLanguage language;
  final VoidCallback onSpeak;
  final VoidCallback onShare;

  @override
  Widget build(BuildContext context) {
    return AppCard(
      radius: 24,
      padding: const EdgeInsets.fromLTRB(18, 16, 14, 18),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Pill(
            text: 'Sign recognized',
            background: AppColors.tealSoft,
            foreground: AppColors.teal,
            padding: EdgeInsets.symmetric(horizontal: 22, vertical: 7),
          ),
          const SizedBox(height: 8),
          Row(
            children: [
              Expanded(
                child: Padding(
                  padding: const EdgeInsets.only(left: 2),
                  child: Text(sign.label(language), style: AppText.bold(31)),
                ),
              ),
              IconButton(
                onPressed: onSpeak,
                icon: const Icon(Icons.volume_up_outlined),
                color: AppColors.primary,
                iconSize: 26,
                tooltip: 'Speak',
              ),
              IconButton(
                onPressed: onShare,
                icon: const Icon(Icons.share_outlined),
                color: AppColors.primary,
                iconSize: 24,
                tooltip: 'Share',
              ),
            ],
          ),
          const SizedBox(height: 4),
          Padding(
            padding: const EdgeInsets.only(left: 2),
            child: Text(
              'Example translation • supported word',
              style: AppText.regular(11),
            ),
          ),
        ],
      ),
    );
  }
}

class _UncertainCard extends StatelessWidget {
  const _UncertainCard();

  @override
  Widget build(BuildContext context) {
    return AppCard(
      color: AppColors.amberSoft,
      borderColor: Colors.transparent,
      radius: 28,
      padding: const EdgeInsets.fromLTRB(20, 14, 20, 18),
      child: SizedBox(
        width: double.infinity,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'We are not sure yet',
              style: AppText.bold(19, AppColors.amberText),
            ),
            const SizedBox(height: 12),
            Text(
              'This sign could not be confirmed.\nFace the camera and try again.',
              style: AppText.regular(13, AppColors.amberText).copyWith(height: 1.45),
            ),
            const SizedBox(height: 34),
            Text(
              'No confirmed translation is shown.',
              style: AppText.regular(11, AppColors.amberText),
            ),
          ],
        ),
      ),
    );
  }
}
