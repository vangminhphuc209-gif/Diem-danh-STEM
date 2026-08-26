import 'package:flutter/material.dart';

/// CustomPainter vẽ overlay cho màn hình quét QR.
/// - Làm mờ vùng ngoài khung ngắm bằng lớp màu bán trong suốt.
/// - Vẽ 4 góc bo tròn xung quanh khung ngắm.
/// - Hiển thị đường quét chạy lên xuống khi [scanLineAnimation] thay đổi.
class QRScannerOverlayPainter extends CustomPainter {
  final double viewfinderSize;
  final double scanLineProgress; // [0.0, 1.0]
  final Color cornerColor;
  final Color scanLineColor;
  final double cornerLength;
  final double cornerRadius;
  final double cornerStrokeWidth;

  const QRScannerOverlayPainter({
    required this.viewfinderSize,
    required this.scanLineProgress,
    this.cornerColor = const Color(0xFF1A56DB),
    this.scanLineColor = const Color(0xFF1A56DB),
    this.cornerLength = 24.0,
    this.cornerRadius = 4.0,
    this.cornerStrokeWidth = 3.5,
  });

  @override
  void paint(Canvas canvas, Size size) {
    final center = Offset(size.width / 2, size.height / 2);
    final half = viewfinderSize / 2;

    final viewfinderRect = Rect.fromCenter(
      center: center,
      width: viewfinderSize,
      height: viewfinderSize,
    );

    // ── Vùng tối bao quanh khung ngắm ──────────────────────────────────────
    final overlayPaint = Paint()..color = Colors.black.withOpacity(0.62);

    // Vẽ 4 vùng tối (top, bottom, left, right) thay vì dùng clipPath
    // để tránh vấn đề anti-aliasing trên một số thiết bị
    canvas
      ..drawRect(Rect.fromLTWH(0, 0, size.width, center.dy - half), overlayPaint)
      ..drawRect(Rect.fromLTWH(0, center.dy + half, size.width, size.height - (center.dy + half)), overlayPaint)
      ..drawRect(Rect.fromLTWH(0, center.dy - half, center.dx - half, viewfinderSize), overlayPaint)
      ..drawRect(Rect.fromLTWH(center.dx + half, center.dy - half, size.width - (center.dx + half), viewfinderSize), overlayPaint);

    // ── Viền mỏng xung quanh khung ngắm ────────────────────────────────────
    final borderPaint = Paint()
      ..color = Colors.white.withOpacity(0.25)
      ..style = PaintingStyle.stroke
      ..strokeWidth = 1.0;
    canvas.drawRect(viewfinderRect, borderPaint);

    // ── 4 góc bo tròn ──────────────────────────────────────────────────────
    final cornerPaint = Paint()
      ..color = cornerColor
      ..style = PaintingStyle.stroke
      ..strokeWidth = cornerStrokeWidth
      ..strokeCap = StrokeCap.round;

    _drawCorners(canvas, viewfinderRect, cornerPaint);

    // ── Đường quét chạy lên xuống ──────────────────────────────────────────
    final scanLineY =
        viewfinderRect.top + viewfinderRect.height * scanLineProgress;

    final scanLinePaint = Paint()
      ..shader = LinearGradient(
        colors: [
          scanLineColor.withOpacity(0),
          scanLineColor.withOpacity(0.9),
          scanLineColor.withOpacity(0),
        ],
      ).createShader(Rect.fromLTWH(
        viewfinderRect.left,
        scanLineY - 2,
        viewfinderRect.width,
        4,
      ))
      ..strokeWidth = 2.5
      ..style = PaintingStyle.stroke;

    canvas.drawLine(
      Offset(viewfinderRect.left + 8, scanLineY),
      Offset(viewfinderRect.right - 8, scanLineY),
      scanLinePaint,
    );
  }

  void _drawCorners(Canvas canvas, Rect rect, Paint paint) {
    final r = cornerRadius;
    final l = cornerLength;

    // ── Góc trên-trái ──
    canvas
      ..drawLine(Offset(rect.left + r, rect.top), Offset(rect.left + l, rect.top), paint)
      ..drawLine(Offset(rect.left, rect.top + r), Offset(rect.left, rect.top + l), paint)
      ..drawArc(Rect.fromLTWH(rect.left, rect.top, r * 2, r * 2), -3.14, 3.14 / 2, false, paint);

    // ── Góc trên-phải ──
    canvas
      ..drawLine(Offset(rect.right - l, rect.top), Offset(rect.right - r, rect.top), paint)
      ..drawLine(Offset(rect.right, rect.top + r), Offset(rect.right, rect.top + l), paint)
      ..drawArc(Rect.fromLTWH(rect.right - r * 2, rect.top, r * 2, r * 2), -3.14 / 2, 3.14 / 2, false, paint);

    // ── Góc dưới-trái ──
    canvas
      ..drawLine(Offset(rect.left + r, rect.bottom), Offset(rect.left + l, rect.bottom), paint)
      ..drawLine(Offset(rect.left, rect.bottom - l), Offset(rect.left, rect.bottom - r), paint)
      ..drawArc(Rect.fromLTWH(rect.left, rect.bottom - r * 2, r * 2, r * 2), 3.14 / 2, 3.14 / 2, false, paint);

    // ── Góc dưới-phải ──
    canvas
      ..drawLine(Offset(rect.right - l, rect.bottom), Offset(rect.right - r, rect.bottom), paint)
      ..drawLine(Offset(rect.right, rect.bottom - l), Offset(rect.right, rect.bottom - r), paint)
      ..drawArc(Rect.fromLTWH(rect.right - r * 2, rect.bottom - r * 2, r * 2, r * 2), 0, 3.14 / 2, false, paint);
  }

  @override
  bool shouldRepaint(QRScannerOverlayPainter oldDelegate) =>
      oldDelegate.scanLineProgress != scanLineProgress ||
      oldDelegate.viewfinderSize != viewfinderSize;
}

/// Widget wrapper cho overlay — tự quản lý animation đường quét.
class QRScannerOverlay extends StatefulWidget {
  final double viewfinderSize;

  const QRScannerOverlay({
    super.key,
    this.viewfinderSize = 260.0,
  });

  @override
  State<QRScannerOverlay> createState() => _QRScannerOverlayState();
}

class _QRScannerOverlayState extends State<QRScannerOverlay>
    with SingleTickerProviderStateMixin {
  late final AnimationController _controller;
  late final Animation<double> _scanAnimation;

  @override
  void initState() {
    super.initState();
    _controller = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 2000),
    )..repeat(reverse: true);

    _scanAnimation = CurvedAnimation(
      parent: _controller,
      curve: Curves.easeInOut,
    );
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AnimatedBuilder(
      animation: _scanAnimation,
      builder: (context, _) {
        return CustomPaint(
          painter: QRScannerOverlayPainter(
            viewfinderSize: widget.viewfinderSize,
            scanLineProgress: _scanAnimation.value,
          ),
          child: const SizedBox.expand(),
        );
      },
    );
  }
}
