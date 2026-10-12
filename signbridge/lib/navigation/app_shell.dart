import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../core/app_theme.dart';
import '../screens/dictionary_screen.dart';
import '../screens/home_screen.dart';
import '../screens/message_builder_screen.dart';
import '../screens/settings_screen.dart';

/// Lets any screen switch the bottom-nav tab.
class ShellController {
  ShellController._();

  static const home = 0;
  static const dictionary = 1;
  static const messages = 2;
  static const settings = 3;

  static final ValueNotifier<int> tab = ValueNotifier<int>(home);

  /// Pops the calling screen's stack back to its tab root, then selects [index].
  static void openTab(BuildContext context, int index) {
    Navigator.of(context).popUntil((route) => route.isFirst);
    tab.value = index;
  }
}

/// Bottom navigation shell. Each tab keeps its own navigator so the bar stays
/// visible on sub-pages (Sign to text, Sign detail, ...), as in the design.
class AppShell extends StatefulWidget {
  const AppShell({super.key});

  @override
  State<AppShell> createState() => _AppShellState();
}

class _AppShellState extends State<AppShell> {
  final _navigatorKeys = List.generate(4, (_) => GlobalKey<NavigatorState>());

  static const _roots = <Widget>[
    HomeScreen(),
    DictionaryScreen(),
    MessageBuilderScreen(),
    SettingsScreen(),
  ];

  Future<void> _handleBack(bool didPop) async {
    if (didPop) return;
    final index = ShellController.tab.value;
    final navigator = _navigatorKeys[index].currentState;
    final handled = await navigator?.maybePop() ?? false;
    if (handled) return;
    if (index != ShellController.home) {
      ShellController.tab.value = ShellController.home;
    } else {
      SystemNavigator.pop();
    }
  }

  void _onTabSelected(int index) {
    if (index == ShellController.tab.value) {
      _navigatorKeys[index].currentState?.popUntil((r) => r.isFirst);
    } else {
      ShellController.tab.value = index;
    }
  }

  @override
  Widget build(BuildContext context) {
    return ValueListenableBuilder<int>(
      valueListenable: ShellController.tab,
      builder: (context, index, _) {
        return PopScope(
          canPop: false,
          onPopInvokedWithResult: (didPop, _) => _handleBack(didPop),
          child: Scaffold(
            backgroundColor: AppColors.background,
            body: IndexedStack(
              index: index,
              children: [
                for (var i = 0; i < _roots.length; i++)
                  Navigator(
                    key: _navigatorKeys[i],
                    onGenerateRoute: (_) => MaterialPageRoute<void>(
                      builder: (_) => _roots[i],
                    ),
                  ),
              ],
            ),
            bottomNavigationBar: AppBottomNav(
              currentIndex: index,
              onTap: _onTabSelected,
            ),
          ),
        );
      },
    );
  }
}

class AppBottomNav extends StatelessWidget {
  const AppBottomNav({
    super.key,
    required this.currentIndex,
    required this.onTap,
  });

  final int currentIndex;
  final ValueChanged<int> onTap;

  static const _items = <(IconData, String)>[
    (Icons.home_outlined, 'Home'),
    (Icons.menu_book_outlined, 'Dictionary'),
    (Icons.message_outlined, 'Messages'),
    (Icons.settings_outlined, 'Settings'),
  ];

  @override
  Widget build(BuildContext context) {
    return Container(
      decoration: const BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.vertical(top: Radius.circular(28)),
        border: Border(top: BorderSide(color: AppColors.border)),
        boxShadow: [
          BoxShadow(
            color: Color(0x0F1C2940),
            blurRadius: 16,
            offset: Offset(0, -4),
          ),
        ],
      ),
      child: SafeArea(
        top: false,
        child: Padding(
          padding: const EdgeInsets.fromLTRB(12, 9, 12, 6),
          child: Row(
            children: [
              for (var i = 0; i < _items.length; i++)
                Expanded(
                  child: _NavItem(
                    icon: _items[i].$1,
                    label: _items[i].$2,
                    selected: i == currentIndex,
                    onTap: () => onTap(i),
                  ),
                ),
            ],
          ),
        ),
      ),
    );
  }
}

class _NavItem extends StatelessWidget {
  const _NavItem({
    required this.icon,
    required this.label,
    required this.selected,
    required this.onTap,
  });

  final IconData icon;
  final String label;
  final bool selected;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    return InkWell(
      onTap: onTap,
      borderRadius: BorderRadius.circular(16),
      child: Padding(
        padding: const EdgeInsets.symmetric(vertical: 2),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            AnimatedContainer(
              duration: const Duration(milliseconds: 180),
              width: 52,
              height: 34,
              decoration: BoxDecoration(
                color: selected ? AppColors.primarySoft : Colors.transparent,
                borderRadius: BorderRadius.circular(14),
              ),
              child: Icon(
                icon,
                size: 24,
                color: selected ? AppColors.primary : AppColors.muted,
              ),
            ),
            const SizedBox(height: 4),
            Text(
              label,
              style: selected
                  ? AppText.bold(10, AppColors.primary)
                  : AppText.regular(10),
            ),
          ],
        ),
      ),
    );
  }
}
