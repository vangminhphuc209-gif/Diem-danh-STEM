import 'package:dartz/dartz.dart';
import '../../../../core/error/failures.dart';
import '../entities/student.dart';
import '../entities/attendance_session.dart';

abstract class AttendanceRepository {
  /// Lấy danh sách học sinh theo [classId]
  Future<Either<Failure, List<Student>>> getStudentsByClass(String classId);

  /// Lưu trạng thái điểm danh cho một danh sách [students] trong [session]
  Future<Either<Failure, void>> saveAttendanceStatus({
    required AttendanceSession session,
    required List<Student> students,
  });
}
