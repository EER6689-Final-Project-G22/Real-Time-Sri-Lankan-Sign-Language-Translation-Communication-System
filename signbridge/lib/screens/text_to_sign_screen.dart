import 'package:flutter/material.dart';

import '../core/app_theme.dart';
import '../data/app_settings.dart';
import '../data/sign_data.dart';
import '../widgets/app_card.dart';
import '../widgets/buttons.dart';
import '../widgets/language_selector.dart';
import '../widgets/page_scaffold.dart';
import '../widgets/sign_video_card.dart';

/// Text & voice -> sign.
///
/// Covers two Figma frames: "Text to sign" (typing) and "Voice input"
/// (listening / review).
///
/// TODO: wire real speech recognition (e.g. speech_to_text with si-LK, ta-LK,
/// en-US locales) into [_listening] / [_recognizedWords].
class TextToSignScreen extends StatefulWidget {
  const TextToSignScreen({super.key, this.startWithVoice = false});

  final bool startWithVoice;

  @override
  State<TextToSignScreen> createState() => _TextToSignScreenState();
}

class _TextToSignScreenState extends State<TextToSignScreen> {
  static const _maxLength = 120;

  AppLanguage _language = AppSettings.instance.language;
  late bool _voiceMode = widget.startWithVoice;

  // Demo defaults match the Figma frames (typed "Water", already translated).
  final _controller = TextEditingController(text: 'Water');
  Sign? _result = SignRepository.water;
  bool _searched = true;

  bool _listening = true;
  String _recognizedWords = 'Water'; // placeholder until STT is connected

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  void _snack(String message) {
    ScaffoldMessenger.of(context)
      ..hideCurrentSnackBar()
      ..showSnackBar(SnackBar(content: Text(message)));
  }

  void _translate() {
    FocusScope.of(context).unfocus();
    setState(() {
      _result = SignRepository.lookup(_controller.text);
      _searched = true;
    });
  }

  void _stopAndReview() {
    setState(() {
      _listening = false;
      _controller.text = _recognizedWords;
      _voiceMode = false;
    });
    _translate();
  }

  void _editRecognized() {
    setState(() {
      _controller.text = _recognizedWords;
      _voiceMode = false;
    });
  }

  void _addToMessage(Sign sign) {
    MessageSequence.add(sign);
    _snack('Added "${sign.label(_language)}" to your message.');
  }

  @override
  Widget build(BuildContext context) {
    return PageScaffold(
      title: _voiceMode ? 'Voice to sign' : 'Text & voice to sign',
      subtitle: _voiceMode
          ? 'Speak a supported word or short phrase.'
          : 'Express your message in a supported language.',
      children: [
        LanguageSelector(
          selected: _language,
          onChanged: (value) => setState(() => _language = value),
        ),
        const SizedBox(height: 16),
        Row(
          children: [
            Expanded(
              child: PillChoice(
                label: 'Type a message',
                selected: !_voiceMode,
                height: 37,
                onTap: () => setState(() => _voiceMode = false),
              ),
            ),
            const SizedBox(width: 12),
            Expanded(
              child: PillChoice(
                label: 'Use your voice',
                selected: _voiceMode,
                height: 37,
                onTap: () => setState(() {
                  _voiceMode = true;
                  _listening = true;
                }),
              ),
            ),
          ],
        ),
        const SizedBox(height: 16),
        if (_voiceMode) ..._voiceContent() else ..._typeContent(),
      ],
    );
  }

  List<Widget> _typeContent() {
    final sign = _result;
    return [
      AppCard(
        radius: 24,
        padding: const EdgeInsets.fromLTRB(20, 16, 20, 14),
        child: ConstrainedBox(
          constraints: const BoxConstraints(minHeight: 98),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text('YOUR MESSAGE', style: AppText.sectionLabel()),
              TextField(
                controller: _controller,
                maxLength: _maxLength,
                maxLines: 2,
                minLines: 1,
                style: AppText.bold(24),
                cursorColor: AppColors.primary,
                onChanged: (_) => setState(() {}),
                onSubmitted: (_) => _translate(),
                decoration: InputDecoration(
                  border: InputBorder.none,
                  isDense: true,
                  counterText: '',
                  hintText: 'Type a supported word',
                  hintStyle: AppText.bold(24, AppColors.border),
                  contentPadding: const EdgeInsets.only(top: 10, bottom: 10),
                ),
              ),
              Align(
                alignment: Alignment.centerRight,
                child: Text(
                  '${_controller.text.length} / $_maxLength',
                  style: AppText.regular(10),
                ),
              ),
            ],
          ),
        ),
      ),
      const SizedBox(height: 16),
      PrimaryButton(
        label: '→ Translate to sign',
        onPressed: _translate,
      ),
      const SizedBox(height: 18),
      if (sign != null) ...[
        SignVideoCard(
          sign: sign,
          language: _language,
          onPlay: () => _snack('Sign video playback is not connected yet.'),
        ),
        const SizedBox(height: 16),
        Row(
          children: [
            Expanded(
              child: SecondaryButton(
                label: 'Repeat',
                onPressed: () =>
                    _snack('Sign video playback is not connected yet.'),
              ),
            ),
            const SizedBox(width: 14),
            Expanded(
              child: SecondaryButton(
                label: 'Add to message',
                onPressed: () => _addToMessage(sign),
              ),
            ),
          ],
        ),
      ] else if (_searched)
        const _UnsupportedCard(),
    ];
  }

  List<Widget> _voiceContent() {
    return [
      AppCard(
        radius: 24,
        padding: const EdgeInsets.symmetric(vertical: 30, horizontal: 20),
        child: SizedBox(
          width: double.infinity,
          child: Column(
            children: [
              Container(
                width: 116,
                height: 116,
                decoration: const BoxDecoration(
                  color: AppColors.primarySoft,
                  shape: BoxShape.circle,
                ),
                child: Center(
                  child: Container(
                    width: 78,
                    height: 78,
                    decoration: const BoxDecoration(
                      color: AppColors.primary,
                      shape: BoxShape.circle,
                    ),
                    child: const Icon(
                      Icons.mic_none,
                      color: Colors.white,
                      size: 26,
                    ),
                  ),
                ),
              ),
              const SizedBox(height: 4),
              Text(
                _listening ? 'Listening...' : 'Paused',
                style: AppText.bold(23),
              ),
              const SizedBox(height: 14),
              Text(
                'Speaking language: ${_language.label}',
                style: AppText.regular(12),
              ),
              const SizedBox(height: 12),
              Text('Tap Stop when you finish.', style: AppText.regular(12)),
            ],
          ),
        ),
      ),
      const SizedBox(height: 18),
      AppCard(
        radius: 24,
        padding: const EdgeInsets.fromLTRB(20, 16, 20, 18),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text('REVIEW YOUR WORDS', style: AppText.sectionLabel(11)),
            const SizedBox(height: 8),
            Row(
              children: [
                Expanded(
                  child: Text(_recognizedWords, style: AppText.bold(23)),
                ),
                TextButton(
                  onPressed: _editRecognized,
                  style: TextButton.styleFrom(
                    foregroundColor: AppColors.primary,
                    padding: const EdgeInsets.symmetric(horizontal: 8),
                    minimumSize: const Size(0, 32),
                  ),
                  child: Text('Edit', style: AppText.bold(12, AppColors.primary)),
                ),
              ],
            ),
          ],
        ),
      ),
      const SizedBox(height: 14),
      PrimaryButton(
        label: 'Stop & review',
        height: 52,
        onPressed: _stopAndReview,
      ),
      const SizedBox(height: 12),
      Center(
        child: Text(
          'Speech may require an internet connection.',
          style: AppText.regular(11),
        ),
      ),
    ];
  }
}

/// Shown when the typed text is not part of the controlled vocabulary.
class _UnsupportedCard extends StatelessWidget {
  const _UnsupportedCard();

  @override
  Widget build(BuildContext context) {
    return AppCard(
      color: AppColors.amberSoft,
      borderColor: Colors.transparent,
      radius: 28,
      padding: const EdgeInsets.fromLTRB(20, 18, 20, 20),
      child: SizedBox(
        width: double.infinity,
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'Not in the supported list yet',
              style: AppText.bold(19, AppColors.amberText),
            ),
            const SizedBox(height: 10),
            Text(
              'Try a different word, or browse the sign dictionary.',
              style: AppText.regular(13, AppColors.amberText).copyWith(height: 1.45),
            ),
          ],
        ),
      ),
    );
  }
}
