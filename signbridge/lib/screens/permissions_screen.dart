import 'package:flutter/material.dart';

import '../core/app_theme.dart';
import '../widgets/app_card.dart';
import '../widgets/buttons.dart';
import '../widgets/page_scaffold.dart';

/// "Your privacy matters" screen.
///
/// Used as the first-run intro (pass [onContinue]) and from Settings
/// (Continue simply closes the screen).
///
/// TODO: request the real runtime permissions when each feature is first used
/// (e.g. permission_handler for camera and microphone).
class PermissionsScreen extends StatelessWidget {
  const PermissionsScreen({super.key, this.onContinue});

  final VoidCallback? onContinue;

  @override
  Widget build(BuildContext context) {
    return PageScaffold(
      title: 'Your privacy matters',
      subtitle: 'You decide what the app can access.',
      showBack: onContinue == null,
      children: [
        const SizedBox(height: 4),
        Center(
          child: Container(
            width: 124,
            height: 124,
            decoration: const BoxDecoration(
              color: AppColors.primarySoft,
              shape: BoxShape.circle,
            ),
            child: const Icon(
              Icons.shield_outlined,
              color: AppColors.primary,
              size: 40,
            ),
          ),
        ),
        const SizedBox(height: 16),
        Center(
          child: Text('Permission, with purpose.', style: AppText.bold(24)),
        ),
        const SizedBox(height: 16),
        Center(
          child: Text('Only enable what you need.', style: AppText.regular(13)),
        ),
        const SizedBox(height: 32),
        const _PermissionCard(
          icon: Icons.photo_camera_outlined,
          title: 'Camera access',
          description: 'Recognise signs in live view.',
        ),
        const SizedBox(height: 18),
        const _PermissionCard(
          icon: Icons.mic_none,
          title: 'Microphone access',
          description: 'Translate spoken words to text.',
        ),
        const SizedBox(height: 28),
        Text(
          'Camera recordings are not saved by default.',
          style: AppText.regular(12),
        ),
        const SizedBox(height: 4),
        Text(
          'Core translation runs on your device.',
          style: AppText.regular(12),
        ),
        const SizedBox(height: 28),
        PrimaryButton(
          label: 'Continue',
          onPressed: onContinue ?? () => Navigator.of(context).maybePop(),
        ),
        const SizedBox(height: 12),
        Center(
          child: Text(
            'You can change access in device settings.',
            style: AppText.regular(11),
          ),
        ),
      ],
    );
  }
}

class _PermissionCard extends StatelessWidget {
  const _PermissionCard({
    required this.icon,
    required this.title,
    required this.description,
  });

  final IconData icon;
  final String title;
  final String description;

  @override
  Widget build(BuildContext context) {
    return AppCard(
      radius: 24,
      padding: const EdgeInsets.fromLTRB(20, 20, 20, 20),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Padding(
            padding: const EdgeInsets.only(top: 3),
            child: Icon(icon, color: AppColors.primary, size: 22),
          ),
          const SizedBox(width: 18),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(title, style: AppText.bold(16)),
                const SizedBox(height: 8),
                Text(description, style: AppText.regular(11)),
                const SizedBox(height: 8),
                Text(
                  'Requested when you use this feature',
                  style: AppText.regular(10),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
