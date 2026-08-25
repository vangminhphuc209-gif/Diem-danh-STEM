import 'dart:typed_data';
import 'package:flutter/services.dart';
import 'package:tflite_flutter/tflite_flutter.dart';
import 'package:image/image.dart' as img;
import '../../domain/services/uniform_classifier_service.dart';

/// Kích thước ảnh đầu vào mà model yêu cầu (thường là 224x224 với MobileNet).
const int _modelInputSize = 224;

/// Ngưỡng để coi là "Đúng đồng phục". Điều chỉnh tuỳ độ chính xác thực tế.
const double _confidenceThreshold = 0.70;

/// Tên asset path của model và labels.
const String _modelAssetPath = 'assets/models/uniform_model.tflite';

class UniformClassifierServiceImpl implements UniformClassifierService {
  Interpreter? _interpreter;
  bool _isInitialized = false;

  // ── BƯỚC 1: Khởi tạo ──────────────────────────────────────────────────────

  @override
  Future<void> initialize() async {
    if (_isInitialized) return;

    // Load model từ assets vào bộ nhớ
    final modelData = await rootBundle.load(_modelAssetPath);
    final modelBytes = modelData.buffer.asUint8List();

    // Tạo Interpreter với option tối ưu cho mobile
    final options = InterpreterOptions()
      ..threads = 2              // Dùng 2 CPU threads
      ..useNnApiForAndroid = true; // Dùng NNAPI trên Android nếu có

    _interpreter = Interpreter.fromBuffer(modelBytes, options: options);
    _isInitialized = true;
  }

  // ── BƯỚC 2: Tiền xử lý ảnh ────────────────────────────────────────────────

  /// Chuyển [imageBytes] (RGBA raw bytes) thành tensor 4D chuẩn [1, H, W, 3].
  /// Normalize pixel từ [0, 255] → [-1.0, 1.0] (chuẩn MobileNet).
  List<List<List<List<double>>>> _preprocessImage({
    required Uint8List imageBytes,
    required int imageWidth,
    required int imageHeight,
  }) {
    // Decode raw bytes thành đối tượng Image có thể resize
    final rawImage = img.Image.fromBytes(
      width: imageWidth,
      height: imageHeight,
      bytes: imageBytes.buffer,
      numChannels: 4, // RGBA
    );

    // Resize về kích thước model yêu cầu
    final resized = img.copyResize(
      rawImage,
      width: _modelInputSize,
      height: _modelInputSize,
    );

    // Tạo tensor 4D: [batch=1, height, width, channels=3]
    final input = List.generate(
      1,
      (_) => List.generate(
        _modelInputSize,
        (y) => List.generate(
          _modelInputSize,
          (x) {
            final pixel = resized.getPixel(x, y);
            // Normalize: (pixel - 127.5) / 127.5 → [-1.0, 1.0]
            return [
              (pixel.r - 127.5) / 127.5,
              (pixel.g - 127.5) / 127.5,
              (pixel.b - 127.5) / 127.5,
            ];
          },
        ),
      ),
    );

    return input;
  }

  // ── BƯỚC 3: Chạy model ────────────────────────────────────────────────────

  @override
  Future<UniformClassificationResult> classify({
    required Uint8List imageBytes,
    required int imageWidth,
    required int imageHeight,
  }) async {
    if (!_isInitialized || _interpreter == null) {
      throw StateError('UniformClassifierService chưa được khởi tạo. '
          'Hãy gọi initialize() trước.');
    }

    // Tiền xử lý ảnh thành tensor đầu vào
    final input = _preprocessImage(
      imageBytes: imageBytes,
      imageWidth: imageWidth,
      imageHeight: imageHeight,
    );

    // Output shape: [1, 2] — 2 class: [sai_dong_phuc, dung_dong_phuc]
    // Điều chỉnh nếu model của bạn có số class khác.
    final output = List.generate(1, (_) => List.filled(2, 0.0));

    // Chạy inference
    _interpreter!.run(input, output);

    // ── BƯỚC 4: Hậu xử lý kết quả ─────────────────────────────────────────
    // output[0][0] = xác suất "Sai đồng phục"
    // output[0][1] = xác suất "Đúng đồng phục"
    final correctUniformScore = output[0][1];
    final isCorrect = correctUniformScore >= _confidenceThreshold;

    return UniformClassificationResult(
      isCorrectUniform: isCorrect,
      confidence: correctUniformScore,
    );
  }

  @override
  void dispose() {
    _interpreter?.close();
    _interpreter = null;
    _isInitialized = false;
  }
}
