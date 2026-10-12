import 'package:flutter/material.dart';

import '../core/app_theme.dart';
import '../navigation/app_shell.dart';
import '../widgets/app_card.dart';
import 'sign_to_text_screen.dart';
import 'text_to_sign_screen.dart';

class HomeScreen extends StatelessWidget {
  const HomeScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: AppColors.background,
      body: SafeArea(
        bottom: false,
        child: SingleChildScrollView(
          padding: const EdgeInsets.fromLTRB(25, 12, 25, 24),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const _Brand(),
              const SizedBox(height: 14),
              Text(
                'Sri Lankan Sign Language, made accessible.',
                style: AppText.regular(11),
              ),
              const SizedBox(height: 26),
              Text('A clearer way', style: AppText.bold(30)),
              Text('to connect.', style: AppText.bold(30, AppColors.primary)),
              const SizedBox(height: 14),
              Text(
                'Choose how you want to communicate.',
                style: AppText.regular(13),
              ),
              const SizedBox(height: 26),
              AppCard(
                color: AppColors.primary,
                radius: 28,
                borderColor: Colors.transparent,
                padding: const EdgeInsets.fromLTRB(20, 20, 20, 22),
                onTap: () => Navigator.of(context).push(
                  MaterialPageRoute<void>(
                    builder: (_) => const SignToTextScreen(),
                  ),
                ),
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.end,
                  children: [
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          const _IconBox(
                            icon: Icons.photo_camera_outlined,
                            background: Color(0x33FFFFFF),
                            color: Colors.white,
                          ),
                          const SizedBox(height: 14),
                          Text(
                            'Sign → Text & speech',
                            style: AppText.bold(21, Colors.white),
                          ),
                          const SizedBox(height: 12),
                          Text(
                            'Use your camera to translate a sign.',
                            style: AppText.regular(12, const Color(0xFFEEEBFF)),
                          ),
                        ],
                      ),
                    ),
                    const Padding(
                      padding: EdgeInsets.only(bottom: 20),
                      child: Icon(
                        Icons.arrow_forward,
                        color: Colors.white,
                        size: 26,
                      ),
                    ),
                  ],
                ),
              ),
              const SizedBox(height: 12),
              AppCard(
                color: AppColors.tealSoft,
                radius: 28,
                borderColor: Colors.transparent,
                padding: const EdgeInsets.fromLTRB(20, 22, 20, 18),
                onTap: () => Navigator.of(context).push(
                  MaterialPageRoute<void>(
                    builder: (_) => const TextToSignScreen(),
                  ),
                ),
                child: Row(
                  crossAxisAlignment: CrossAxisAlignment.end,
                  children: [
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          const _IconBox(
                            icon: Icons.message_outlined,
                            background: Colors.white,
                            color: AppColors.teal,
                          ),
                          const SizedBox(height: 12),
                          Text('Text & voice → Sign', style: AppText.bold(21)),
                          const SizedBox(height: 8),
                          Text(
                            'Turn supported words into signs.',
                            style: AppText.regular(12, AppColors.teal),
                          ),
                        ],
                      ),
                    ),
                    const Padding(
                      padding: EdgeInsets.only(bottom: 16),
                      child: Icon(
                        Icons.arrow_forward,
                        color: AppColors.teal,
                        size: 26,
                      ),
                    ),
                  ],
                ),
              ),
              const SizedBox(height: 22),
              AppCard(
                radius: 24,
                padding: const EdgeInsets.symmetric(horizontal: 18, vertical: 22),
                onTap: () =>
                    ShellController.openTab(context, ShellController.dictionary),
                child: Row(
                  children: [
                    const Icon(
                      Icons.menu_book_outlined,
                      color: AppColors.primary,
                      size: 24,
                    ),
                    const SizedBox(width: 18),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            'Explore the sign dictionary',
                            style: AppText.bold(15),
                          ),
                          const SizedBox(height: 7),
                          Text(
                            'Everyday words. Clear demonstrations.',
                            style: AppText.regular(11),
                          ),
                        ],
                      ),
                    ),
                    const Icon(
                      Icons.arrow_forward,
                      color: AppColors.primary,
                      size: 24,
                    ),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _Brand extends StatelessWidget {
  const _Brand();

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        Container(
          width: 42,
          height: 42,
          decoration: BoxDecoration(
            color: AppColors.primary,
            borderRadius: BorderRadius.circular(12),
          ),
          child: const Icon(Icons.message_outlined, color: Colors.white, size: 22),
        ),
        const SizedBox(width: 12),
        Text('SignBridge', style: AppText.bold(24)),
        const Spacer(),
        const Pill(
          text: 'Offline ready',
          background: AppColors.tealSoft,
          foreground: AppColors.teal,
          fontSize: 10,
          padding: EdgeInsets.symmetric(horizontal: 12, vertical: 8),
        ),
      ],
    );
  }
}

class _IconBox extends StatelessWidget {
  const _IconBox({
    required this.icon,
    required this.background,
    required this.color,
  });

  final IconData icon;
  final Color background;
  final Color color;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: 43,
      height: 43,
      decoration: BoxDecoration(
        color: background,
        borderRadius: BorderRadius.circular(14),
      ),
      child: Icon(icon, color: color, size: 22),
    );
  }
}
