import 'package:equatable/equatable.dart';
import '../../domain/entities/student.dart';

abstract class AttendanceState extends Equatable {
  const AttendanceState();

  @override
  List<Object?> get props => [];
}

/// Trạng thái khởi đầu, chưa có dữ liệu nào.
class AttendanceInitial extends AttendanceState {
  const AttendanceInitial();
}

/// Đang tải dữ liệu lần đầu — hiển thị skeleton/spinner toàn trang.
class AttendanceLoading extends AttendanceState {
  const AttendanceLoading();
}

/// Đã có dữ liệu học sinh. Đây là "stable state" trung tâm của toàn feature.
///
/// - [students]: danh sách hiện tại (luôn được giữ nguyên khi xảy ra lỗi nhỏ).
/// - [session]: phiên điểm danh đang hoạt động.
/// - [isSyncing]: true khi đang đồng bộ ngầm với server (hiện indicator nhỏ, không mất UI).
/// - [pendingCount]: số bản ghi điểm danh chưa được đồng bộ lên server.
class AttendanceLoaded extends AttendanceState {
  final List<Student> students;
  final String classId;
  final bool isSyncing;
  final int pendingCount;

  const AttendanceLoaded({
    required this.students,
    required this.classId,
    this.isSyncing = false,
    this.pendingCount = 0,
  });

  AttendanceLoaded copyWith({
    List<Student>? students,
    String? classId,
    bool? isSyncing,
    int? pendingCount,
  }) {
    return AttendanceLoaded(
      students: students ?? this.students,
      classId: classId ?? this.classId,
      isSyncing: isSyncing ?? this.isSyncing,
      pendingCount: pendingCount ?? this.pendingCount,
    );
  }

  @override
  List<Object?> get props => [students, classId, isSyncing, pendingCount];
}

/// Lỗi nghiêm trọng khi tải lần đầu (không có cache, không có mạng).
class AttendanceError extends AttendanceState {
  final String message;

  const AttendanceError({required this.message});

  @override
  List<Object?> get props => [message];
}

/// Cảnh báo không có mạng — dữ liệu vẫn được hiển thị từ cache.
/// Không thay thế [AttendanceLoaded], thường kết hợp với banner nhỏ trên UI.
class AttendanceOfflineWarning extends AttendanceState {
  final List<Student> students;
  final String classId;
  final String warningMessage;

  const AttendanceOfflineWarning({
    required this.students,
    required this.classId,
    this.warningMessage = 'Bạn đang ở chế độ offline. Dữ liệu sẽ được đồng bộ khi có mạng.',
  });

  @override
  List<Object?> get props => [students, classId, warningMessage];
}
