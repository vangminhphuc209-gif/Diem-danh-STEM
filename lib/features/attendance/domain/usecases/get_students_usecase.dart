import 'package:dartz/dartz.dart';
import 'package:equatable/equatable.dart';

import '../../../../core/error/failures.dart';
import '../../../../core/usecases/usecase.dart';
import '../entities/student.dart';
import '../repositories/attendance_repository.dart';

class GetStudentsUseCase implements UseCase<List<Student>, GetStudentsParams> {
  final AttendanceRepository repository;

  GetStudentsUseCase(this.repository);

  @override
  Future<Either<Failure, List<Student>>> call(GetStudentsParams params) async {
    return await repository.getStudentsByClass(params.classId);
  }
}

class GetStudentsParams extends Equatable {
  final String classId;

  const GetStudentsParams({required this.classId});

  @override
  List<Object?> get props => [classId];
}
