import 'package:flutter/material.dart';

import '../core/app_theme.dart';
import '../data/app_settings.dart';
import '../data/sign_data.dart';
import '../widgets/app_card.dart';
import '../widgets/buttons.dart';
import '../widgets/page_scaffold.dart';
import 'sign_detail_screen.dart';

class DictionaryScreen extends StatefulWidget {
  const DictionaryScreen({super.key});

  @override
  State<DictionaryScreen> createState() => _DictionaryScreenState();
}

class _DictionaryScreenState extends State<DictionaryScreen> {
  final _searchController = TextEditingController();
  String _category = 'All';

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final signs = SignRepository.search(_searchController.text, _category);
    final language = AppSettings.instance.language;

    return PageScaffold(
      title: 'Sign dictionary',
      subtitle: 'Discover supported everyday signs.',
      children: [
        const SizedBox(height: 8),
        _SearchField(
          controller: _searchController,
          onChanged: (_) => setState(() {}),
          onVoiceSearch: () {
            // connect speech_to_text for voice search.
            ScaffoldMessenger.of(context)
              ..hideCurrentSnackBar()
              ..showSnackBar(
                const SnackBar(content: Text('Voice search is not connected yet.')),
              );
          },
        ),
        const SizedBox(height: 14),
        SingleChildScrollView(
          scrollDirection: Axis.horizontal,
          child: Row(
            children: [
              for (final category in SignRepository.categories) ...[
                PillChoice(
                  label: category,
                  selected: category == _category,
                  horizontalPadding: 22,
                  onTap: () => setState(() => _category = category),
                ),
                const SizedBox(width: 11),
              ],
            ],
          ),
        ),
        const SizedBox(height: 18),
        Row(
          crossAxisAlignment: CrossAxisAlignment.baseline,
          textBaseline: TextBaseline.alphabetic,
          children: [
            Expanded(
              child: Text('Everyday essentials', style: AppText.bold(21)),
            ),
            Text('Local library', style: AppText.regular(11, AppColors.teal)),
          ],
        ),
        const SizedBox(height: 14),
        if (signs.isEmpty)
          Padding(
            padding: const EdgeInsets.symmetric(vertical: 32),
            child: Center(
              child: Text(
                'No supported signs match your search.',
                style: AppText.regular(13),
              ),
            ),
          )
        else
          for (var i = 0; i < signs.length; i++) ...[
            _SignTile(
              sign: signs[i],
              language: language,
              accentIsTeal: i.isEven,
              onTap: () => Navigator.of(context).push(
                MaterialPageRoute<void>(
                  builder: (_) => SignDetailScreen(sign: signs[i]),
                ),
              ),
            ),
            const SizedBox(height: 16),
          ],
      ],
    );
  }
}

class _SearchField extends StatelessWidget {
  const _SearchField({
    required this.controller,
    required this.onChanged,
    required this.onVoiceSearch,
  });

  final TextEditingController controller;
  final ValueChanged<String> onChanged;
  final VoidCallback onVoiceSearch;

  @override
  Widget build(BuildContext context) {
    return Container(
      height: 54,
      padding: const EdgeInsets.only(left: 20, right: 12),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(22),
        border: Border.all(color: AppColors.border),
      ),
      child: Row(
        children: [
          const Icon(Icons.search, color: AppColors.muted, size: 24),
          const SizedBox(width: 14),
          Expanded(
            child: TextField(
              controller: controller,
              onChanged: onChanged,
              style: AppText.regular(13, AppColors.ink),
              cursorColor: AppColors.primary,
              decoration: InputDecoration(
                border: InputBorder.none,
                hintText: 'Search a word...',
                hintStyle: AppText.regular(13),
              ),
            ),
          ),
          IconButton(
            onPressed: onVoiceSearch,
            icon: const Icon(Icons.mic_none),
            color: AppColors.primary,
            iconSize: 20,
            tooltip: 'Voice search',
          ),
        ],
      ),
    );
  }
}

class _SignTile extends StatelessWidget {
  const _SignTile({
    required this.sign,
    required this.language,
    required this.accentIsTeal,
    required this.onTap,
  });

  final Sign sign;
  final AppLanguage language;
  final bool accentIsTeal;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final soft = accentIsTeal ? AppColors.tealSoft : AppColors.primarySoft;
    final strong = accentIsTeal ? AppColors.teal : AppColors.primary;
    return AppCard(
      radius: 24,
      padding: const EdgeInsets.fromLTRB(17, 14, 20, 14),
      onTap: onTap,
      child: Row(
        children: [
          Container(
            width: 53,
            height: 53,
            decoration: BoxDecoration(
              color: soft,
              borderRadius: BorderRadius.circular(16),
            ),
            child: Icon(Icons.play_arrow_outlined, color: strong, size: 32),
          ),
          const SizedBox(width: 14),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(sign.label(language), style: AppText.bold(16)),
                const SizedBox(height: 6),
                Text(sign.hint, style: AppText.regular(11)),
              ],
            ),
          ),
          const Icon(Icons.arrow_forward, color: AppColors.muted, size: 22),
        ],
      ),
    );
  }
}
