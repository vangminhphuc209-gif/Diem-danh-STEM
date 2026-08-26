import 'package:equatable/equatable.dart';
import '../../domain/entities/attendance_session.dart';

abstract class AttendanceEvent extends Equatable {
  const AttendanceEvent();

  @override
  List<Object?> get props => [];
}

/// Tải danh sách học sinh cho [classId] trong [session].
class LoadStudents extends AttendanceEvent {
  final String classId;
  final AttendanceSession session;

  const LoadStudents({required this.classId, required this.session});

  @override
  List<Object?> get props => [classId, session];
}

/// Đánh dấu học sinh CÓ MẶT (thường sau khi quét QR/mã code thành công).
class MarkStudentPresent extends AttendanceEvent {
  final String studentCode;

  const MarkStudentPresent({required this.studentCode});

  @override
  List<Object?> get props => [studentCode];
}

/// Đánh dấu học sinh VẮNG MẶT thủ công bằng [studentId].
class MarkStudentAbsent extends AttendanceEvent {
  final String studentId;

  const MarkStudentAbsent({required this.studentId});

  @override
  List<Object?> get props => [studentId];
}

/// Yêu cầu đồng bộ thủ công dữ liệu điểm danh đang chờ offline lên server.
class SyncOfflineData extends AttendanceEvent {
  const SyncOfflineData();
}
