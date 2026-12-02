import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';


class AppColors {
  AppColors._();

  static const background = Color(0xFFF8F9FF);
  static const primary = Color(0xFF6051DD);
  static const primarySoft = Color(0xFFEEEBFF);
  static const ink = Color(0xFF1C2940);
  static const muted = Color(0xFF76829A);
  static const teal = Color(0xFF129A8A);
  static const tealSoft = Color(0xFFE0F5F1);
  static const border = Color(0xFFE6EAF4);
  static const amberSoft = Color(0xFFFFF0CC);
  static const amberText = Color(0xFF9B5D00);
  static const switchOff = Color(0xFFE3E8F2);

  // Camera preview
  static const camera = Color(0xFF16213A);
  static const cameraAccent = Color(0xFF5FE3D0);
  static const cameraText = Color(0xFFE0E7F1);
  static const cameraMuted = Color(0xFFA3B4CA);
}

/// Inter text styles used across the design.
class AppText {
  AppText._();

  static TextStyle bold(double size, [Color color = AppColors.ink]) =>
      GoogleFonts.inter(
        fontSize: size,
        fontWeight: FontWeight.w700,
        color: color,
      );

  static TextStyle regular(double size, [Color color = AppColors.muted]) =>
      GoogleFonts.inter(
        fontSize: size,
        fontWeight: FontWeight.w400,
        color: color,
      );

  /// Small uppercase section label, e.g. "OUTPUT LANGUAGE".
  static TextStyle sectionLabel([double size = 10]) => GoogleFonts.inter(
        fontSize: size,
        fontWeight: FontWeight.w700,
        color: AppColors.muted,
        letterSpacing: 0.6,
      );
}

class AppTheme {
  AppTheme._();

  static ThemeData get light {
    final base = ThemeData(
      useMaterial3: true,
      colorScheme: ColorScheme.fromSeed(
        seedColor: AppColors.primary,
        primary: AppColors.primary,
        surface: AppColors.background,
      ),
      scaffoldBackgroundColor: AppColors.background,
    );
    return base.copyWith(
      textTheme: GoogleFonts.interTextTheme(base.textTheme),
      splashFactory: InkRipple.splashFactory,
    );
  }
}
