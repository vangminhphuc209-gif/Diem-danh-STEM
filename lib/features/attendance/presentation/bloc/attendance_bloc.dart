import 'package:flutter_bloc/flutter_bloc.dart';

import '../../domain/entities/attendance_session.dart';
import '../../domain/entities/student.dart';
import '../../domain/usecases/get_students_usecase.dart';
import '../../domain/usecases/mark_attendance_usecase.dart';
import 'attendance_event.dart';
import 'attendance_state.dart';

class AttendanceBloc extends Bloc<AttendanceEvent, AttendanceState> {
  final GetStudentsUseCase getStudentsUseCase;
  final MarkAttendanceUseCase markAttendanceUseCase;

  // Giữ session hiện tại để dùng lại trong các event Mark mà không cần truyền lại
  AttendanceSession? _currentSession;

  AttendanceBloc({
    required this.getStudentsUseCase,
    required this.markAttendanceUseCase,
  }) : super(const AttendanceInitial()) {
    on<LoadStudents>(_onLoadStudents);
    on<MarkStudentPresent>(_onMarkStudentPresent);
    on<MarkStudentAbsent>(_onMarkStudentAbsent);
    on<SyncOfflineData>(_onSyncOfflineData);
  }

  // ---------------------------------------------------------------------------
  // Handler: LoadStudents
  // ---------------------------------------------------------------------------
  Future<void> _onLoadStudents(
    LoadStudents event,
    Emitter<AttendanceState> emit,
  ) async {
    _currentSession = event.session;
    emit(const AttendanceLoading());

    final result = await getStudentsUseCase(
      GetStudentsParams(classId: event.classId),
    );

    result.fold(
      (failure) {
        // Phân biệt lỗi mạng (có cache) vs lỗi nghiêm trọng (không có gì)
        if (failure.message.contains('Cache Not Found') ||
            failure.message.contains('ServerFailure')) {
          emit(AttendanceError(message: failure.message));
        } else {
          emit(AttendanceError(message: failure.message));
        }
      },
      (students) {
        // Kiểm tra nếu data từ cache thì hiển thị offline warning
        // (Repository sẽ throw ServerFailure nếu remote fail nhưng có cache → Right)
        emit(AttendanceLoaded(
          students: students,
          classId: event.classId,
        ));
      },
    );
  }

  // ---------------------------------------------------------------------------
  // Handler: MarkStudentPresent (từ quét QR code)
  // ---------------------------------------------------------------------------
  Future<void> _onMarkStudentPresent(
    MarkStudentPresent event,
    Emitter<AttendanceState> emit,
  ) async {
    final currentState = state;
    if (currentState is! AttendanceLoaded) return;

    // Cập nhật lạc quan (optimistic update) ngay lập tức — không chờ server
    final studentIndex = currentState.students.indexWhere(
      (s) => s.studentCode == event.studentCode,
    );

    if (studentIndex == -1) {
      // Mã quét không khớp với học sinh nào trong danh sách
      emit(currentState.copyWith()); // giữ nguyên state, BLoC listener xử lý thông báo
      return;
    }

    final updatedStudents = List<Student>.from(currentState.students);
    updatedStudents[studentIndex] =
        updatedStudents[studentIndex].copyWith(isPresent: true);

    // Emit ngay để UI cập nhật tức thời, không bị lag
    emit(currentState.copyWith(students: updatedStudents, isSyncing: true));

    await _persistAttendance(
      emit: emit,
      currentState: currentState.copyWith(students: updatedStudents),
      updatedStudents: updatedStudents,
    );
  }

  // ---------------------------------------------------------------------------
  // Handler: MarkStudentAbsent (thủ công)
  // ---------------------------------------------------------------------------
  Future<void> _onMarkStudentAbsent(
    MarkStudentAbsent event,
    Emitter<AttendanceState> emit,
  ) async {
    final currentState = state;
    if (currentState is! AttendanceLoaded) return;

    final studentIndex = currentState.students.indexWhere(
      (s) => s.id == event.studentId,
    );

    if (studentIndex == -1) return;

    final updatedStudents = List<Student>.from(currentState.students);
    updatedStudents[studentIndex] =
        updatedStudents[studentIndex].copyWith(isPresent: false);

    emit(currentState.copyWith(students: updatedStudents, isSyncing: true));

    await _persistAttendance(
      emit: emit,
      currentState: currentState.copyWith(students: updatedStudents),
      updatedStudents: updatedStudents,
    );
  }

  // ---------------------------------------------------------------------------
  // Handler: SyncOfflineData (đồng bộ thủ công)
  // ---------------------------------------------------------------------------
  Future<void> _onSyncOfflineData(
    SyncOfflineData event,
    Emitter<AttendanceState> emit,
  ) async {
    final currentState = state;
    if (currentState is! AttendanceLoaded && currentState is! AttendanceOfflineWarning) return;

    final students = currentState is AttendanceLoaded
        ? currentState.students
        : (currentState as AttendanceOfflineWarning).students;
    final classId = currentState is AttendanceLoaded
        ? currentState.classId
        : (currentState as AttendanceOfflineWarning).classId;

    if (_currentSession == null) return;

    emit(AttendanceLoaded(
      students: students,
      classId: classId,
      isSyncing: true,
    ));

    final result = await markAttendanceUseCase(
      MarkAttendanceParams(session: _currentSession!, students: students),
    );

    result.fold(
      (failure) {
        // Lỗi sync → quay lại Loaded bình thường, giữ nguyên danh sách
        emit(AttendanceOfflineWarning(
          students: students,
          classId: classId,
          warningMessage: 'Đồng bộ thất bại: ${failure.message}',
        ));
      },
      (_) {
        emit(AttendanceLoaded(
          students: students,
          classId: classId,
          isSyncing: false,
          pendingCount: 0,
        ));
      },
    );
  }

  // ---------------------------------------------------------------------------
  // Helper: Lưu kết quả điểm danh và cập nhật state sau khi lưu
  // ---------------------------------------------------------------------------
  Future<void> _persistAttendance({
    required Emitter<AttendanceState> emit,
    required AttendanceLoaded currentState,
    required List<Student> updatedStudents,
  }) async {
    if (_currentSession == null) {
      emit(currentState.copyWith(isSyncing: false));
      return;
    }

    final result = await markAttendanceUseCase(
      MarkAttendanceParams(
        session: _currentSession!,
        students: updatedStudents,
      ),
    );

    result.fold(
      (failure) {
        // LỖI: Không xóa danh sách! Hiển thị offline warning nhưng giữ nguyên dữ liệu đã cập nhật.
        emit(AttendanceOfflineWarning(
          students: updatedStudents,
          classId: currentState.classId,
          warningMessage:
              'Không thể đồng bộ ngay. Dữ liệu được lưu cục bộ và sẽ tự đồng bộ khi có mạng.',
        ));
      },
      (_) {
        // Thành công: tắt indicator syncing
        emit(currentState.copyWith(isSyncing: false));
      },
    );
  }
}
