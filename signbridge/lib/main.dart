import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import 'core/app_theme.dart';
import 'data/app_settings.dart';
import 'navigation/app_shell.dart';
import 'screens/permissions_screen.dart';
import 'screens/splash_screen.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  SystemChrome.setSystemUIOverlayStyle(const SystemUiOverlayStyle(
    statusBarColor: Colors.transparent,
    statusBarIconBrightness: Brightness.dark,
    statusBarBrightness: Brightness.light,
  ));
  runApp(const SignBridgeApp());
}

class SignBridgeApp extends StatelessWidget {
  const SignBridgeApp({super.key});

  @override
  Widget build(BuildContext context) {
    return ListenableBuilder(
      listenable: AppSettings.instance,
      builder: (context, _) {
        return MaterialApp(
          title: 'SignBridge',
          debugShowCheckedModeBanner: false,
          theme: AppTheme.light,
          // "Large text" setting from the Settings screen.
          builder: (context, child) {
            final media = MediaQuery.of(context);
            return MediaQuery(
              data: media.copyWith(
                textScaler: TextScaler.linear(
                  AppSettings.instance.largeText ? 1.75 : 1.0,
                ),
              ),
              child: child!,
            );
          },
          home: const _Root(),
        );
      },
    );
  }
}

enum _Stage { splash, permissions, app }

/// Launch flow: splash screen -> privacy / permissions intro -> main app.
///
/// TODO: remember that onboarding was completed (shared_preferences) so the
/// privacy screen is only shown on first launch.
class _Root extends StatefulWidget {
  const _Root();

  @override
  State<_Root> createState() => _RootState();
}

class _RootState extends State<_Root> {
  _Stage _stage = _Stage.splash;

  @override
  Widget build(BuildContext context) {
    final Widget child;
    switch (_stage) {
      case _Stage.splash:
        child = SplashScreen(
          key: const ValueKey('splash'),
          onFinished: () => setState(() => _stage = _Stage.permissions),
        );
      case _Stage.permissions:
        child = PermissionsScreen(
          key: const ValueKey('permissions'),
          onContinue: () => setState(() => _stage = _Stage.app),
        );
      case _Stage.app:
        child = const AppShell(key: ValueKey('app'));
    }
    return AnimatedSwitcher(
      duration: const Duration(milliseconds: 450),
      child: child,
    );
  }
}