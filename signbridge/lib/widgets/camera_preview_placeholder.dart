import 'package:flutter/material.dart';

import '../core/app_theme.dart';
import '../data/sign_data.dart';
import 'app_card.dart';

/// Dark "live view" card with hand-frame brackets.
///
/// TODO: replace the placeholder content with a real camera preview, e.g.
/// `CameraPreview(controller)` from the `camera` package, then feed frames to
/// MediaPipe + TFLite. Keep the overlay (badge, brackets, captions) on top.
class CameraPreviewPlaceholder extends StatelessWidget {
  const CameraPreviewPlaceholder({
    super.key,
    required this.language,
    this.isLive = true,
  });

  final AppLanguage language;
  final bool isLive;

  @override
  Widget build(BuildContext context) {
    return Container(
      height: 263,
      width: double.infinity,
      decoration: BoxDecoration(
        color: AppColors.camera,
        borderRadius: BorderRadius.circular(28),
      ),
      child: Stack(
        children: [
          Positioned.fill(
            child: CustomPaint(painter: _FrameBracketsPainter()),
          ),
          Positioned(
            left: 17,
            top: 16,
            child: Pill(
              text: isLive ? 'LIVE VIEW' : 'CAMERA OFF',
              background: isLive ? AppColors.teal : AppColors.muted,
              foreground: Colors.white,
              fontSize: 12,
              padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 8),
            ),
          ),
          Positioned(
            right: 31,
            top: 24,
            child: Text(
              language.label,
              style: AppText.regular(11, const Color(0xFFD9E2EF)),
            ),
          ),
          Positioned(
            top: 112,
            left: 0,
            right: 0,
            child: Column(
              children: [
                const Icon(
                  Icons.photo_camera_outlined,
                  size: 24,
                  color: AppColors.cameraAccent,
                ),
                const SizedBox(height: 20),
                Text(
                  'Position your hands inside the frame',
                  style: AppText.regular(11, AppColors.cameraText),
                ),
              ],
            ),
          ),
          Positioned(
            bottom: 21,
            left: 0,
            right: 0,
            child: Center(
              child: Text(
                'Camera preview • no recording stored',
                style: AppText.regular(10, AppColors.cameraMuted),
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _FrameBracketsPainter extends CustomPainter {
  @override
  void paint(Canvas canvas, Size size) {
    final paint = Paint()
      ..color = AppColors.cameraAccent
      ..strokeWidth = 2
      ..style = PaintingStyle.stroke
      ..strokeCap = StrokeCap.square;

    const left = 40.0;
    const top = 66.0;
    const arm = 23.0;
    final right = size.width - 40;
    final bottom = size.height - 45;

    void corner(double x, double y, double dx, double dy) {
      canvas.drawLine(Offset(x, y), Offset(x + dx * arm, y), paint);
      canvas.drawLine(Offset(x, y), Offset(x, y + dy * arm), paint);
    }

    corner(left, top, 1, 1);
    corner(right, top, -1, 1);
    corner(left, bottom, 1, -1);
    corner(right, bottom, -1, -1);
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}
