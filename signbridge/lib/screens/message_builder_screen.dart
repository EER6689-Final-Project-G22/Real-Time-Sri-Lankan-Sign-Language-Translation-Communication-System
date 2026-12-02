import 'dart:async';

import 'package:flutter/material.dart';

import '../core/app_theme.dart';
import '../data/app_settings.dart';
import '../data/sign_data.dart';
import '../widgets/app_card.dart';
import '../widgets/buttons.dart';
import '../widgets/page_scaffold.dart';
import '../widgets/sign_video_card.dart';

class MessageBuilderScreen extends StatelessWidget {
  const MessageBuilderScreen({super.key});

  Future<void> _pickSign(BuildContext context) async {
    final language = AppSettings.instance.language;
    final picked = await showModalBottomSheet<Sign>(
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
              Text('Add a supported word', style: AppText.bold(21)),
              const SizedBox(height: 12),
              Flexible(
                child: ListView(
                  shrinkWrap: true,
                  children: [
                    for (final sign in SignRepository.signs)
                      ListTile(
                        contentPadding: EdgeInsets.zero,
                        title: Text(sign.label(language), style: AppText.bold(16)),
                        subtitle: Text(sign.hint, style: AppText.regular(11)),
                        trailing: const Icon(Icons.add, color: AppColors.primary),
                        onTap: () => Navigator.of(sheetContext).pop(sign),
                      ),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
    if (picked != null) MessageSequence.add(picked);
  }

  void _play(BuildContext context) {
    final items = MessageSequence.items.value;
    if (items.isEmpty) {
      ScaffoldMessenger.of(context)
        ..hideCurrentSnackBar()
        ..showSnackBar(
          const SnackBar(content: Text('Add at least one sign to play.')),
        );
      return;
    }
    showModalBottomSheet<void>(
      context: context,
      backgroundColor: Colors.white,
      isScrollControlled: true,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(28)),
      ),
      builder: (_) => _SequencePlayer(
        signs: [for (final item in items) item.sign],
        language: AppSettings.instance.language,
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return PageScaffold(
      title: 'Message builder',
      subtitle: 'Build a message with supported signs.',
      children: [
        const SizedBox(height: 14),
        AppCard(
          color: AppColors.tealSoft,
          borderColor: Colors.transparent,
          radius: 22,
          padding: const EdgeInsets.fromLTRB(20, 14, 20, 14),
          child: SizedBox(
            width: double.infinity,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text('Controlled vocabulary',
                    style: AppText.bold(15, AppColors.teal)),
                const SizedBox(height: 6),
                Text(
                  'Selected phrases only • no full grammar translation',
                  style: AppText.regular(10, AppColors.teal),
                ),
              ],
            ),
          ),
        ),
        const SizedBox(height: 18),
        Text('Your sign sequence', style: AppText.bold(21)),
        const SizedBox(height: 6),
        Text('Drag to reorder. Tap × to remove.', style: AppText.regular(12)),
        const SizedBox(height: 16),
        ValueListenableBuilder<List<SequenceItem>>(
          valueListenable: MessageSequence.items,
          builder: (context, items, _) {
            if (items.isEmpty) {
              return Padding(
                padding: const EdgeInsets.symmetric(vertical: 28),
                child: Center(
                  child: Text(
                    'No signs yet. Add a supported word to begin.',
                    style: AppText.regular(13),
                  ),
                ),
              );
            }
            return ReorderableListView.builder(
              shrinkWrap: true,
              physics: const NeverScrollableScrollPhysics(),
              buildDefaultDragHandles: false,
              itemCount: items.length,
              onReorder: MessageSequence.reorder,
              proxyDecorator: (child, index, animation) =>
                  Material(color: Colors.transparent, child: child),
              itemBuilder: (context, index) {
                final item = items[index];
                return Padding(
                  key: ValueKey(item.id),
                  padding: const EdgeInsets.only(bottom: 16),
                  child: _SequenceTile(
                    number: index + 1,
                    label: item.sign.label(AppSettings.instance.language),
                    index: index,
                    onRemove: () => MessageSequence.removeAt(index),
                  ),
                );
              },
            );
          },
        ),
        const SizedBox(height: 4),
        AppCard(
          radius: 20,
          padding: const EdgeInsets.symmetric(horizontal: 17, vertical: 12),
          onTap: () => _pickSign(context),
          child: SizedBox(
            height: 28,
            child: Row(
              children: [
                const Icon(Icons.add, color: AppColors.primary, size: 28),
                Expanded(
                  child: Center(
                    child: Text('Add a supported word', style: AppText.bold(14)),
                  ),
                ),
                const SizedBox(width: 28),
              ],
            ),
          ),
        ),
        const SizedBox(height: 16),
        PrimaryButton(
          label: 'Play sequence',
          icon: Icons.play_arrow_outlined,
          onPressed: () => _play(context),
        ),
      ],
    );
  }
}

class _SequenceTile extends StatelessWidget {
  const _SequenceTile({
    required this.number,
    required this.label,
    required this.index,
    required this.onRemove,
  });

  final int number;
  final String label;
  final int index;
  final VoidCallback onRemove;

  @override
  Widget build(BuildContext context) {
    return AppCard(
      radius: 24,
      padding: const EdgeInsets.fromLTRB(19, 22, 14, 22),
      child: Row(
        children: [
          SizedBox(
            width: 38,
            child: Text(
              number.toString().padLeft(2, '0'),
              style: AppText.bold(16, AppColors.primary),
            ),
          ),
          Expanded(child: Text(label, style: AppText.bold(19))),
          ReorderableDragStartListener(
            index: index,
            child: const Padding(
              padding: EdgeInsets.symmetric(horizontal: 12, vertical: 2),
              child: Icon(Icons.drag_indicator, color: AppColors.muted, size: 24),
            ),
          ),
          InkResponse(
            onTap: onRemove,
            radius: 22,
            child: const Padding(
              padding: EdgeInsets.all(6),
              child: Icon(Icons.close, color: AppColors.muted, size: 22),
            ),
          ),
        ],
      ),
    );
  }
}

/// Steps through the sequence, one sign at a time.
/// replace the timer with real sign-video playback and advance when the clip finishes
class _SequencePlayer extends StatefulWidget {
  const _SequencePlayer({required this.signs, required this.language});

  final List<Sign> signs;
  final AppLanguage language;

  @override
  State<_SequencePlayer> createState() => _SequencePlayerState();
}

class _SequencePlayerState extends State<_SequencePlayer> {
  int _index = 0;
  Timer? _timer;

  @override
  void initState() {
    super.initState();
    _timer = Timer.periodic(const Duration(seconds: 2), (timer) {
      if (_index >= widget.signs.length - 1) {
        timer.cancel();
        return;
      }
      setState(() => _index++);
    });
  }

  @override
  void dispose() {
    _timer?.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final sign = widget.signs[_index];
    return SafeArea(
      child: Padding(
        padding: const EdgeInsets.fromLTRB(25, 20, 25, 16),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Row(
              children: [
                Expanded(
                  child: Text('Playing sequence', style: AppText.bold(21)),
                ),
                Text(
                  '${_index + 1} / ${widget.signs.length}',
                  style: AppText.bold(12, AppColors.primary),
                ),
              ],
            ),
            const SizedBox(height: 16),
            SignVideoCard(sign: sign, language: widget.language),
            const SizedBox(height: 16),
            Center(
              child: Text(sign.label(widget.language), style: AppText.bold(28)),
            ),
            const SizedBox(height: 16),
            PrimaryButton(
              label: 'Close',
              onPressed: () => Navigator.of(context).pop(),
            ),
          ],
        ),
      ),
    );
  }
}
