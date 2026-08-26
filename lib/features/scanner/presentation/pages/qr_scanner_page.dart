import 'dart:async';
import 'package:audioplayers/audioplayers.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:haptic_feedback/haptic_feedback.dart';
import 'package:mobile_scanner/mobile_scanner.dart';
import '../../../../core/theme/app_theme.dart';
import '../../../attendance/presentation/bloc/attendance_bloc.dart';
import '../../../attendance/presentation/bloc/attendance_event.dart';
import '../../../scanner/domain/services/uniform_classifier_service.dart';
import '../widgets/qr_scanner_overlay.dart';

class QRScannerPage extends StatefulWidget {
  /// Service phân loại đồng phục — được inject từ bên ngoài (DI)
  final UniformClassifierService classifierService;

  const QRScannerPage({super.key, required this.classifierService});

  @override
  State<QRScannerPage> createState() => _QRScannerPageState();
}

class _QRScannerPageState extends State<QRScannerPage>
    with SingleTickerProviderStateMixin {
  // ── Camera & Scanner ───────────────────────────────────────────────────────
  late final MobileScannerController _scannerController;

  // ── Chống quét đúp (Duplicate Scan Guard) ─────────────────────────────────
  // Volatile bool — ngăn xử lý nhiều barcode trong cùng 1 frame burst.
  bool _isProcessing = false;

  // Cooldown timer: sau khi quét thành công, khoá 2 giây trước khi quét tiếp.
  Timer? _cooldownTimer;

  // ── Audio ──────────────────────────────────────────────────────────────────
  late final AudioPlayer _audioPlayer;

  // ── Feedback State cho UI ──────────────────────────────────────────────────
  _ScanFeedback? _lastFeedback;

  // ── Animation: hiệu ứng flash khi quét thành công ─────────────────────────
  late final AnimationController _flashController;
  late final Animation<double> _flashAnimation;

  @override
  void initState() {
    super.initState();

    _scannerController = MobileScannerController(
      facing: CameraFacing.back,
      detectionSpeed: DetectionSpeed.noDuplicates, // SDK-level chống đúp
      returnImage: true, // Cần ảnh để chạy TFLite
    );

    _audioPlayer = AudioPlayer();
    _audioPlayer.setSource(AssetSource('audio/beep.mp3'));
    _audioPlayer.setReleaseMode(ReleaseMode.stop);

    _flashController = AnimationController(
      vsync: this,
      duration: const Duration(milliseconds: 400),
    );
    _flashAnimation = Tween<double>(begin: 0, end: 1).animate(
      CurvedAnimation(parent: _flashController, curve: Curves.easeOut),
    );
  }

  @override
  void dispose() {
    _scannerController.dispose();
    _audioPlayer.dispose();
    _cooldownTimer?.cancel();
    _flashController.dispose();
    super.dispose();
  }

  // ── Core: Xử lý kết quả quét ─────────────────────────────────────────────

  Future<void> _onBarcodeDetected(BarcodeCapture capture) async {
    // Guard 1: Đang xử lý → bỏ qua toàn bộ frame này
    if (_isProcessing) return;

    final barcodes = capture.barcodes;
    if (barcodes.isEmpty) return;

    final rawValue = barcodes.first.rawValue;
    if (rawValue == null || rawValue.isEmpty) return;

    // Guard 2: Khoá ngay lập tức để không có coroutine nào khác vào được
    _isProcessing = true;
    _scannerController.stop(); // Tạm dừng camera

    try {
      // ── BƯỚC A: Phân loại đồng phục qua TFLite ───────────────────────────
      final image = capture.image;
      bool uniformOk = true; // Mặc định bỏ qua nếu không có ảnh

      if (image != null) {
        uniformOk = await _classifyUniform(image);
      }

      if (!uniformOk) {
        // Đồng phục sai → không điểm danh, cảnh báo và tiếp tục quét
        await _onUniformRejected(rawValue);
        return;
      }

      // ── BƯỚC B: Phản hồi cảm giác + âm thanh ─────────────────────────────
      await _triggerSuccessFeedback();

      // ── BƯỚC C: Gửi Event lên BLoC ────────────────────────────────────────
      if (mounted) {
        context
            .read<AttendanceBloc>()
            .add(MarkStudentPresent(studentCode: rawValue));

        setState(() {
          _lastFeedback = _ScanFeedback.success(rawValue);
        });
      }

      // ── BƯỚC D: Cooldown 2 giây rồi mới cho quét tiếp ─────────────────────
      _cooldownTimer = Timer(const Duration(seconds: 2), () {
        if (mounted) {
          _isProcessing = false;
          _scannerController.start();
        }
      });
    } catch (e) {
      // Lỗi bất ngờ → mở khoá ngay để không treo app
      _isProcessing = false;
      _scannerController.start();
    }
  }

  /// Chạy TFLite trên ảnh frame hiện tại.
  Future<bool> _classifyUniform(MobileScannerImage image) async {
    try {
      final result = await widget.classifierService.classify(
        imageBytes: image.bytes,
        imageWidth: image.width,
        imageHeight: image.height,
      );

      debugPrint('[TFLite] $result');
      return result.isCorrectUniform;
    } catch (e) {
      // Nếu model lỗi → không chặn điểm danh, chỉ log
      debugPrint('[TFLite Error] $e');
      return true;
    }
  }

  /// Xử lý khi đồng phục bị từ chối.
  Future<void> _onUniformRejected(String code) async {
    await HapticFeedback.vibrate(); // rung dài = cảnh báo
    if (mounted) {
      setState(() => _lastFeedback = _ScanFeedback.uniformError(code));
      // Mở khoá sau 1.5 giây để thử lại
      _cooldownTimer = Timer(const Duration(milliseconds: 1500), () {
        if (mounted) {
          _isProcessing = false;
          _scannerController.start();
        }
      });
    }
  }

  /// Rung nhẹ + phát tiếng bíp khi quét thành công.
  Future<void> _triggerSuccessFeedback() async {
    // Haptic: rung ngắn, nhẹ nhàng (light impact)
    await Haptics.vibrate(HapticsType.light);

    // Âm thanh: bíp
    await _audioPlayer.seek(Duration.zero);
    await _audioPlayer.resume();

    // Flash trắng nhẹ
    _flashController.forward(from: 0);
  }

  // ── Build ─────────────────────────────────────────────────────────────────

  @override
  Widget build(BuildContext context) {
    const viewfinderSize = 260.0;

    return Scaffold(
      backgroundColor: Colors.black,
      extendBodyBehindAppBar: true,

      appBar: AppBar(
        backgroundColor: Colors.transparent,
        foregroundColor: Colors.white,
        elevation: 0,
        title: const Text(
          'Quét mã học sinh',
          style: TextStyle(color: Colors.white, fontWeight: FontWeight.w700),
        ),
        actions: [
          // Toggle đèn flash
          _FlashToggleButton(controller: _scannerController),
          // Toggle camera trước/sau
          IconButton(
            icon: const Icon(Icons.flip_camera_ios_rounded),
            tooltip: 'Đổi camera',
            onPressed: _scannerController.switchCamera,
          ),
        ],
      ),

      body: Stack(
        fit: StackFit.expand,
        children: [
          // ── Camera Feed ────────────────────────────────────────────────────
          MobileScanner(
            controller: _scannerController,
            onDetect: _onBarcodeDetected,
          ),

          // ── Overlay (vùng tối + khung ngắm + đường quét) ──────────────────
          const QRScannerOverlay(viewfinderSize: viewfinderSize),

          // ── Flash trắng khi quét thành công ───────────────────────────────
          FadeTransition(
            opacity: _flashAnimation.drive(
              Tween(begin: 0.0, end: 0.35).chain(
                CurveTween(curve: Curves.easeOut),
              ),
            ),
            child: Container(color: Colors.white),
          ),

          // ── Label hướng dẫn bên dưới khung ngắm ──────────────────────────
          _GuideLabel(viewfinderSize: viewfinderSize),

          // ── Banner phản hồi: thành công / lỗi đồng phục ──────────────────
          if (_lastFeedback != null)
            _FeedbackBanner(feedback: _lastFeedback!),

          // ── Badge AI: đang phân tích ──────────────────────────────────────
          if (_isProcessing)
            const _ProcessingIndicator(),
        ],
      ),
    );
  }
}

// ─────────────────────────────────────────────────────────────────────────────
// Data class cho trạng thái feedback
// ─────────────────────────────────────────────────────────────────────────────

class _ScanFeedback {
  final bool isSuccess;
  final String studentCode;
  final String message;

  const _ScanFeedback._({
    required this.isSuccess,
    required this.studentCode,
    required this.message,
  });

  factory _ScanFeedback.success(String code) => _ScanFeedback._(
        isSuccess: true,
        studentCode: code,
        message: '✅  Điểm danh thành công — $code',
      );

  factory _ScanFeedback.uniformError(String code) => _ScanFeedback._(
        isSuccess: false,
        studentCode: code,
        message: '⚠️  Không đúng đồng phục — Vui lòng kiểm tra lại',
      );
}

// ─────────────────────────────────────────────────────────────────────────────
// Sub-widgets
// ─────────────────────────────────────────────────────────────────────────────

class _FlashToggleButton extends StatefulWidget {
  final MobileScannerController controller;
  const _FlashToggleButton({required this.controller});

  @override
  State<_FlashToggleButton> createState() => _FlashToggleButtonState();
}

class _FlashToggleButtonState extends State<_FlashToggleButton> {
  TorchState _torchState = TorchState.off;

  @override
  Widget build(BuildContext context) {
    return IconButton(
      icon: Icon(
        _torchState == TorchState.on
            ? Icons.flash_on_rounded
            : Icons.flash_off_rounded,
      ),
      tooltip: 'Đèn flash',
      onPressed: () async {
        await widget.controller.toggleTorch();
        setState(() {
          _torchState = _torchState == TorchState.on
              ? TorchState.off
              : TorchState.on;
        });
      },
    );
  }
}

class _GuideLabel extends StatelessWidget {
  final double viewfinderSize;
  const _GuideLabel({required this.viewfinderSize});

  @override
  Widget build(BuildContext context) {
    final screenHeight = MediaQuery.of(context).size.height;
    final centerY = screenHeight / 2;
    final bottom = screenHeight - centerY - viewfinderSize / 2 - 20;

    return Positioned(
      bottom: bottom,
      left: 0,
      right: 0,
      child: const Text(
        'Đưa mã QR vào khung ngắm',
        textAlign: TextAlign.center,
        style: TextStyle(
          color: Colors.white,
          fontSize: 14,
          fontWeight: FontWeight.w500,
          shadows: [Shadow(color: Colors.black54, blurRadius: 8)],
        ),
      ),
    );
  }
}

class _FeedbackBanner extends StatelessWidget {
  final _ScanFeedback feedback;
  const _FeedbackBanner({required this.feedback});

  @override
  Widget build(BuildContext context) {
    return Positioned(
      bottom: 40,
      left: 24,
      right: 24,
      child: AnimatedSwitcher(
        duration: const Duration(milliseconds: 300),
        child: Container(
          key: ValueKey(feedback.studentCode + feedback.isSuccess.toString()),
          padding: const EdgeInsets.symmetric(horizontal: 20, vertical: 14),
          decoration: BoxDecoration(
            color: feedback.isSuccess
                ? AppColors.secondary.withOpacity(0.92)
                : AppColors.error.withOpacity(0.92),
            borderRadius: BorderRadius.circular(14),
          ),
          child: Text(
            feedback.message,
            style: const TextStyle(
              color: Colors.white,
              fontSize: 14,
              fontWeight: FontWeight.w600,
            ),
            textAlign: TextAlign.center,
          ),
        ),
      ),
    );
  }
}

class _ProcessingIndicator extends StatelessWidget {
  const _ProcessingIndicator();

  @override
  Widget build(BuildContext context) {
    return Positioned(
      top: 120,
      left: 0,
      right: 0,
      child: Center(
        child: Container(
          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
          decoration: BoxDecoration(
            color: Colors.black.withOpacity(0.7),
            borderRadius: BorderRadius.circular(24),
          ),
          child: const Row(
            mainAxisSize: MainAxisSize.min,
            children: [
              SizedBox(
                width: 14,
                height: 14,
                child: CircularProgressIndicator(
                  strokeWidth: 2,
                  color: Colors.white,
                ),
              ),
              SizedBox(width: 10),
              Text(
                'AI đang phân tích đồng phục...',
                style: TextStyle(color: Colors.white, fontSize: 12),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
