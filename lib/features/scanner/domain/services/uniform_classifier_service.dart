import 'dart:typed_data';
import 'package:flutter/foundation.dart';

/// Kết quả phân loại đồng phục từ model AI.
class UniformClassificationResult {
  /// true = Đúng đồng phục, false = Sai đồng phục
  final bool isCorrectUniform;

  /// Độ tin cậy trong khoảng [0.0, 1.0]
  final double confidence;

  const UniformClassificationResult({
    required this.isCorrectUniform,
    required this.confidence,
  });

  @override
  String toString() =>
      'UniformClassificationResult('
      'isCorrectUniform: $isCorrectUniform, '
      'confidence: ${(confidence * 100).toStringAsFixed(1)}%)';
}

/// Contract (interface) cho dịch vụ phân loại đồng phục.
/// Tuân thủ DIP — lớp trên chỉ phụ thuộc vào abstraction này.
abstract class UniformClassifierService {
  /// Khởi tạo model từ assets. Gọi một lần duy nhất khi app start.
  Future<void> initialize();

  /// Phân loại ảnh [imageBytes] (raw RGBA/JPEG bytes) và trả về kết quả.
  /// [imageWidth] và [imageHeight] là kích thước gốc của frame ảnh.
  Future<UniformClassificationResult> classify({
    required Uint8List imageBytes,
    required int imageWidth,
    required int imageHeight,
  });

  /// Giải phóng tài nguyên model khi không còn dùng.
  void dispose();
}
