import 'package:flutter/material.dart';

import '../core/app_theme.dart';
import '../data/sign_data.dart';
import 'app_card.dart';

/// Lavender card standing in for the validated sign video.
///
/// TODO: swap the play button for a real player (video_player / GIF / avatar)
/// that plays the practitioner-reviewed asset for [sign].
class SignVideoCard extends StatelessWidget {
  const SignVideoCard({
    super.key,
    required this.sign,
    required this.language,
    this.large = false,
    this.onPlay,
  });

  final Sign sign;
  final AppLanguage language;
  final bool large;
  final VoidCallback? onPlay;

  @override
  Widget build(BuildContext context) {
    final circle = large ? 81.0 : 62.0;
    return Container(
      height: large ? 284 : 178,
      width: double.infinity,
      decoration: BoxDecoration(
        color: AppColors.primarySoft,
        borderRadius: BorderRadius.circular(large ? 32 : 30),
      ),
      padding: const EdgeInsets.fromLTRB(20, 18, 20, 22),
      child: Column(
        children: [
          Align(
            alignment: Alignment.centerLeft,
            child: Pill(
              text: 'SLSL • ${sign.label(language)}',
              background: Colors.white,
              foreground: AppColors.primary,
              padding: const EdgeInsets.symmetric(horizontal: 26, vertical: 7),
            ),
          ),
          Expanded(
            child: Center(
              child: Material(
                color: Colors.white,
                shape: const CircleBorder(),
                child: InkWell(
                  customBorder: const CircleBorder(),
                  onTap: onPlay,
                  child: SizedBox(
                    width: circle,
                    height: circle,
                    child: Icon(
                      Icons.play_arrow_outlined,
                      size: large ? 52 : 40,
                      color: AppColors.primary,
                    ),
                  ),
                ),
              ),
            ),
          ),
          Text('Validated sign video', style: AppText.bold(13, AppColors.primary)),
          const SizedBox(height: 5),
          Text(
            'Media placeholder • practitioner-reviewed asset',
            style: AppText.regular(10),
          ),
        ],
      ),
    );
  }
}
