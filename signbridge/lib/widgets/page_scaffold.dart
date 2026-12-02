import 'package:flutter/material.dart';

import '../core/app_theme.dart';
import '../navigation/app_shell.dart';

/// Standard sub-page layout: back chevron, 23pt title, 11pt subtitle, then content.
class PageScaffold extends StatelessWidget {
  const PageScaffold({
    super.key,
    required this.title,
    required this.subtitle,
    required this.children,
    this.showBack = true,
  });

  final String title;
  final String subtitle;
  final List<Widget> children;
  final bool showBack;

  void _goBack(BuildContext context) {
    final navigator = Navigator.of(context);
    if (navigator.canPop()) {
      navigator.pop();
    } else {
      // Root page of a tab: go back to the Home tab.
      ShellController.tab.value = ShellController.home;
    }
  }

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
              Row(
                children: [
                  if (showBack)
                    InkResponse(
                      onTap: () => _goBack(context),
                      radius: 24,
                      child: const SizedBox(
                        width: 34,
                        height: 44,
                        child: Align(
                          alignment: Alignment.centerLeft,
                          child: Icon(
                            Icons.chevron_left_rounded,
                            size: 34,
                            color: AppColors.primary,
                          ),
                        ),
                      ),
                    ),
                  Expanded(
                    child: Text(title, style: AppText.bold(23)),
                  ),
                ],
              ),
              const SizedBox(height: 8),
              Text(subtitle, style: AppText.regular(11)),
              const SizedBox(height: 18),
              ...children,
            ],
          ),
        ),
      ),
    );
  }
}
