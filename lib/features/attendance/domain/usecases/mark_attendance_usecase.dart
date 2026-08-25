import 'package:dartz/dartz.dart';
import 'package:equatable/equatable.dart';

import '../../../../core/error/failures.dart';
import '../../../../core/usecases/usecase.dart';
import '../entities/attendance_session.dart';
import '../entities/student.dart';
import '../repositories/attendance_repository.dart';

class MarkAttendanceUseCase implements UseCase<void, MarkAttendanceParams> {
  final AttendanceRepository repository;

  MarkAttendanceUseCase(this.repository);

  @override
  Future<Either<Failure, void>> call(MarkAttendanceParams params) async {
    return await repository.saveAttendanceStatus(
      session: params.session,
      students: params.students,
    );
  }
}

class MarkAttendanceParams extends Equatable {
  final AttendanceSession session;
  final List<Student> students;

  const MarkAttendanceParams({
    required this.session,
    required this.students,
  });

  @override
  List<Object?> get props => [session, students];
}
