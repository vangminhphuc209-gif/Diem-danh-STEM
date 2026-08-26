import 'package:dartz/dartz.dart';

import '../../../../core/error/failures.dart';
import '../../../../core/network/network_info.dart';
import '../../domain/entities/attendance_session.dart';
import '../../domain/entities/student.dart';
import '../../domain/repositories/attendance_repository.dart';
import '../datasources/attendance_local_data_source.dart';
import '../datasources/attendance_remote_data_source.dart';
import '../models/student_model.dart';
import '../models/attendance_session_model.dart';

class AttendanceRepositoryImpl implements AttendanceRepository {
  final AttendanceRemoteDataSource remoteDataSource;
  final AttendanceLocalDataSource localDataSource;
  final NetworkInfo networkInfo;

  AttendanceRepositoryImpl({
    required this.remoteDataSource,
    required this.localDataSource,
    required this.networkInfo,
  });

  @override
  Future<Either<Failure, List<Student>>> getStudentsByClass(String classId) async {
    if (await networkInfo.isConnected) {
      try {
        final remoteStudents = await remoteDataSource.getStudentsByClass(classId);
        await localDataSource.cacheStudents(classId, remoteStudents);
        
        // Cố gắng đồng bộ dữ liệu điểm danh còn kẹt ở local
        await _syncPendingAttendance();
        
        return Right(remoteStudents);
      } catch (e) {
        return Left(ServerFailure(e.toString()));
      }
    } else {
      try {
        final localStudents = await localDataSource.getCachedStudents(classId);
        return Right(localStudents);
      } catch (e) {
        return Left(CacheFailure(e.toString()));
      }
    }
  }

  @override
  Future<Either<Failure, void>> saveAttendanceStatus({
    required AttendanceSession session,
    required List<Student> students,
  }) async {
    final studentModels = students.map((s) => StudentModel(
      id: s.id, 
      name: s.name, 
      studentCode: s.studentCode, 
      isPresent: s.isPresent
    )).toList();

    if (await networkInfo.isConnected) {
      try {
        await remoteDataSource.saveAttendanceStatus(session, studentModels);
        await _syncPendingAttendance();
        return const Right(null);
      } catch (e) {
        return Left(ServerFailure(e.toString()));
      }
    } else {
      try {
        await localDataSource.cacheAttendanceStatus(session, studentModels);
        return const Right(null);
      } catch (e) {
        return Left(CacheFailure(e.toString()));
      }
    }
  }
  
  Future<void> _syncPendingAttendance() async {
    try {
      final unsyncedList = await localDataSource.getUnsyncedAttendance();
      if (unsyncedList.isNotEmpty) {
        for (var data in unsyncedList) {
          final sessionModel = AttendanceSessionModel.fromJson(data['session']);
          final students = (data['students'] as List).map((s) => StudentModel.fromJson(s)).toList();
          await remoteDataSource.saveAttendanceStatus(sessionModel, students);
        }
        await localDataSource.clearUnsyncedAttendance();
      }
    } catch (e) {
      // Bỏ qua lỗi đồng bộ ngầm để không làm gián đoạn luồng chính
    }
  }
}
