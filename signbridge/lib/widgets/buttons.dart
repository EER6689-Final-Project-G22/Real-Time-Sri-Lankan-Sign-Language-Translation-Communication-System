import 'package:flutter/material.dart';

import '../core/app_theme.dart';

/// Full-width filled button (e.g. "Stop camera", "Play sequence").
class PrimaryButton extends StatelessWidget {
  const PrimaryButton({
    super.key,
    required this.label,
    required this.onPressed,
    this.icon,
    this.height = 54,
  });

  final String label;
  final VoidCallback? onPressed;
  final IconData? icon;
  final double height;

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      width: double.infinity,
      height: height,
      child: FilledButton(
        onPressed: onPressed,
        style: FilledButton.styleFrom(
          backgroundColor: AppColors.primary,
          foregroundColor: Colors.white,
          padding: const EdgeInsets.symmetric(horizontal: 18),
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(18)),
        ),
        child: SizedBox(
          width: double.infinity,
          child: Stack(
            alignment: Alignment.center,
            children: [
              if (icon != null)
                Align(
                  alignment: Alignment.centerLeft,
                  child: Icon(icon, size: 22, color: Colors.white),
                ),
              Text(label, style: AppText.bold(15, Colors.white)),
            ],
          ),
        ),
      ),
    );
  }
}

/// Compact white button with a border (e.g. "Repeat", "Add to message").
class SecondaryButton extends StatelessWidget {
  const SecondaryButton({
    super.key,
    required this.label,
    required this.onPressed,
    this.height = 36,
  });

  final String label;
  final VoidCallback? onPressed;
  final double height;

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      height: height,
      child: OutlinedButton(
        onPressed: onPressed,
        style: OutlinedButton.styleFrom(
          backgroundColor: Colors.white,
          foregroundColor: AppColors.ink,
          side: const BorderSide(color: AppColors.border),
          padding: EdgeInsets.zero,
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(16)),
        ),
        child: Text(label, style: AppText.regular(12, AppColors.ink)),
      ),
    );
  }
}

/// Centered bold text link (e.g. "Wrong result? Correct or try again").
class TextLink extends StatelessWidget {
  const TextLink({super.key, required this.text, required this.onTap});

  final String text;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return Center(
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(8),
        child: Padding(
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
          child: Text(text, style: AppText.bold(12, AppColors.primary)),
        ),
      ),
    );
  }
}

/// Selectable chip used for languages, categories and the type/voice toggle.
class PillChoice extends StatelessWidget {
  const PillChoice({
    super.key,
    required this.label,
    required this.selected,
    required this.onTap,
    this.bold = false,
    this.horizontalPadding = 0,
    this.height = 36,
  });

  final String label;
  final bool selected;
  final VoidCallback onTap;
  final bool bold;
  final double horizontalPadding;
  final double height;

  @override
  Widget build(BuildContext context) {
    final textColor = selected ? Colors.white : AppColors.muted;
    final style = bold || selected
        ? AppText.bold(12, selected ? Colors.white : AppColors.ink)
        : AppText.regular(12, textColor);
    return Material(
      color: selected ? AppColors.primary : Colors.white,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(16),
        side: BorderSide(
          color: selected ? AppColors.primary : AppColors.border,
        ),
      ),
      clipBehavior: Clip.antiAlias,
      child: InkWell(
        onTap: onTap,
        child: SizedBox(
          height: height,
          child: Padding(
            padding: EdgeInsets.symmetric(horizontal: horizontalPadding),
            child: Center(
              widthFactor: horizontalPadding > 0 ? 1 : null,
              child: Text(label, style: style),
            ),
          ),
        ),
      ),
    );
  }
}
