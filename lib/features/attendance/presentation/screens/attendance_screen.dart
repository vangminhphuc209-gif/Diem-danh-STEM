import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import '../../../../core/theme/app_theme.dart';
import '../../domain/entities/attendance_session.dart';
import '../bloc/attendance_bloc.dart';
import '../bloc/attendance_event.dart';
import '../bloc/attendance_state.dart';
import '../widgets/student_card.dart';

class AttendanceScreen extends StatelessWidget {
  final String classId;
  final AttendanceSession session;

  const AttendanceScreen({
    super.key,
    required this.classId,
    required this.session,
  });

  @override
  Widget build(BuildContext context) {
    return BlocProvider.value(
      value: context.read<AttendanceBloc>()
        ..add(LoadStudents(classId: classId, session: session)),
      child: const _AttendanceView(),
    );
  }
}

class _AttendanceView extends StatelessWidget {
  const _AttendanceView();

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      // ── AppBar ───────────────────────────────────────────────────────────────
      appBar: AppBar(
        title: BlocBuilder<AttendanceBloc, AttendanceState>(
          buildWhen: (prev, curr) =>
              curr is AttendanceLoaded || curr is AttendanceOfflineWarning,
          builder: (context, state) {
            final classId = state is AttendanceLoaded
                ? state.classId
                : (state is AttendanceOfflineWarning ? state.classId : '');
            return Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text('Điểm danh STEM'),
                if (classId.isNotEmpty)
                  Text(
                    'Lớp $classId',
                    style: const TextStyle(
                      fontSize: 12,
                      fontWeight: FontWeight.w400,
                      color: Colors.white70,
                    ),
                  ),
              ],
            );
          },
        ),
        actions: [
          // Nút đồng bộ thủ công
          BlocBuilder<AttendanceBloc, AttendanceState>(
            builder: (context, state) {
              if (state is AttendanceOfflineWarning) {
                return IconButton(
                  tooltip: 'Đồng bộ dữ liệu',
                  icon: const Icon(Icons.cloud_upload_outlined),
                  onPressed: () =>
                      context.read<AttendanceBloc>().add(const SyncOfflineData()),
                );
              }
              if (state is AttendanceLoaded && state.isSyncing) {
                return const Padding(
                  padding: EdgeInsets.all(14),
                  child: SizedBox(
                    width: 20,
                    height: 20,
                    child: CircularProgressIndicator(
                      strokeWidth: 2,
                      color: Colors.white,
                    ),
                  ),
                );
              }
              return const SizedBox.shrink();
            },
          ),
        ],
      ),

      // ── Body ─────────────────────────────────────────────────────────────────
      body: BlocConsumer<AttendanceBloc, AttendanceState>(
        // listener xử lý SnackBar — không rebuild UI
        listener: (context, state) {
          if (state is AttendanceOfflineWarning) {
            ScaffoldMessenger.of(context).showSnackBar(
              SnackBar(
                content: Row(
                  children: [
                    const Icon(Icons.wifi_off_rounded,
                        color: Colors.white, size: 18),
                    const SizedBox(width: 8),
                    Expanded(child: Text(state.warningMessage)),
                  ],
                ),
                backgroundColor: const Color(0xFF374151),
                behavior: SnackBarBehavior.floating,
                margin: const EdgeInsets.fromLTRB(16, 0, 16, 80),
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(10),
                ),
                action: SnackBarAction(
                  label: 'Đồng bộ',
                  textColor: const Color(0xFF93C5FD),
                  onPressed: () => context
                      .read<AttendanceBloc>()
                      .add(const SyncOfflineData()),
                ),
              ),
            );
          }
        },
        builder: (context, state) {
          return switch (state) {
            AttendanceInitial() => const _InitialView(),
            AttendanceLoading() => const _LoadingView(),
            AttendanceError(:final message) => _ErrorView(
                message: message,
                onRetry: () => context.read<AttendanceBloc>().add(
                      LoadStudents(
                        classId: '',
                        session: AttendanceSession(
                          sessionId: '',
                          date: DateTime.now(),
                          classId: '',
                        ),
                      ),
                    ),
              ),
            AttendanceLoaded(:final students, :final classId) =>
              _StudentListView(students: students, classId: classId),
            AttendanceOfflineWarning(:final students, :final classId) =>
              _StudentListView(
                students: students,
                classId: classId,
                isOffline: true,
              ),
            _ => const SizedBox.shrink(),
          };
        },
      ),

      // ── FAB: Thumb-Zone — góc dưới phải, dễ bấm 1 tay ──────────────────────
      floatingActionButton: BlocBuilder<AttendanceBloc, AttendanceState>(
        buildWhen: (prev, curr) =>
            curr is AttendanceLoaded || curr is AttendanceOfflineWarning,
        builder: (context, state) {
          final canScan =
              state is AttendanceLoaded || state is AttendanceOfflineWarning;
          return AnimatedScale(
            scale: canScan ? 1.0 : 0.0,
            duration: const Duration(milliseconds: 250),
            curve: Curves.easeOutBack,
            child: SizedBox(
              width: AppSpacing.fabSize + 20, // to hơn FAB mặc định
              height: AppSpacing.fabSize,
              child: FloatingActionButton.extended(
                heroTag: 'scan_fab',
                icon: const Icon(Icons.qr_code_scanner_rounded, size: 26),
                label: const Text(
                  'Quét mã',
                  style: TextStyle(fontWeight: FontWeight.w700, fontSize: 15),
                ),
                onPressed: () => _openScanner(context),
              ),
            ),
          );
        },
      ),
      floatingActionButtonLocation: FloatingActionButtonLocation.endFloat,
    );
  }

  void _openScanner(BuildContext context) {
    // Navigator.push đến màn hình camera — để bạn tích hợp mobile_scanner sau
    // Ví dụ: khi scan thành công gọi:
    // context.read<AttendanceBloc>().add(MarkStudentPresent(studentCode: code));
    ScaffoldMessenger.of(context).showSnackBar(
      const SnackBar(content: Text('Mở camera quét QR...')),
    );
  }
}

// ── Sub-views ─────────────────────────────────────────────────────────────────

class _StudentListView extends StatelessWidget {
  final List students;
  final String classId;
  final bool isOffline;

  const _StudentListView({
    required this.students,
    required this.classId,
    this.isOffline = false,
  });

  @override
  Widget build(BuildContext context) {
    final presentCount = students.where((s) => s.isPresent).length;

    return Column(
      children: [
        // ── Offline banner ──────────────────────────────────────────────────
        if (isOffline) const _OfflineBanner(),

        // ── Stats bar ───────────────────────────────────────────────────────
        _StatsBar(
          total: students.length,
          present: presentCount,
        ),

        // ── List ────────────────────────────────────────────────────────────
        Expanded(
          child: ListView.separated(
            padding: const EdgeInsets.fromLTRB(
              AppSpacing.md,
              AppSpacing.sm,
              AppSpacing.md,
              // Đảm bảo phần tử cuối không bị FAB che khuất (Thumb-Zone padding)
              AppSpacing.fabSize + AppSpacing.lg + AppSpacing.md,
            ),
            itemCount: students.length,
            separatorBuilder: (_, __) =>
                const SizedBox(height: AppSpacing.sm),
            itemBuilder: (context, index) {
              final student = students[index];
              return StudentCard(
                student: student,
                onMarkPresent: () => context
                    .read<AttendanceBloc>()
                    .add(MarkStudentPresent(studentCode: student.studentCode)),
                onMarkAbsent: () => context
                    .read<AttendanceBloc>()
                    .add(MarkStudentAbsent(studentId: student.id)),
              );
            },
          ),
        ),
      ],
    );
  }
}

class _StatsBar extends StatelessWidget {
  final int total;
  final int present;

  const _StatsBar({required this.total, required this.present});

  @override
  Widget build(BuildContext context) {
    final absent = total - present;
    final ratio = total == 0 ? 0.0 : present / total;

    return Container(
      padding: const EdgeInsets.symmetric(
        horizontal: AppSpacing.md,
        vertical: AppSpacing.sm + 4,
      ),
      decoration: const BoxDecoration(
        color: Colors.white,
        border: Border(bottom: BorderSide(color: AppColors.outline)),
      ),
      child: Column(
        children: [
          Row(
            children: [
              _StatItem(
                icon: Icons.people_alt_rounded,
                label: 'Tổng số',
                value: '$total',
                color: AppColors.primary,
              ),
              const SizedBox(width: AppSpacing.lg),
              _StatItem(
                icon: Icons.check_circle_rounded,
                label: 'Có mặt',
                value: '$present',
                color: AppColors.secondary,
              ),
              const SizedBox(width: AppSpacing.lg),
              _StatItem(
                icon: Icons.cancel_rounded,
                label: 'Vắng',
                value: '$absent',
                color: AppColors.error,
              ),
            ],
          ),
          const SizedBox(height: AppSpacing.sm),
          // Progress bar tỷ lệ có mặt
          ClipRRect(
            borderRadius: BorderRadius.circular(4),
            child: LinearProgressIndicator(
              value: ratio,
              minHeight: 6,
              backgroundColor: AppColors.errorContainer,
              valueColor: const AlwaysStoppedAnimation(AppColors.secondary),
            ),
          ),
        ],
      ),
    );
  }
}

class _StatItem extends StatelessWidget {
  final IconData icon;
  final String label;
  final String value;
  final Color color;

  const _StatItem({
    required this.icon,
    required this.label,
    required this.value,
    required this.color,
  });

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        Icon(icon, color: color, size: 16),
        const SizedBox(width: 4),
        Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(value,
                style: TextStyle(
                    fontSize: 15, fontWeight: FontWeight.w700, color: color)),
            Text(label,
                style: const TextStyle(fontSize: 11, color: Color(0xFF6B7280))),
          ],
        ),
      ],
    );
  }
}

class _OfflineBanner extends StatelessWidget {
  const _OfflineBanner();

  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.symmetric(
          horizontal: AppSpacing.md, vertical: AppSpacing.sm),
      color: const Color(0xFFFEF3C7),
      child: const Row(
        children: [
          Icon(Icons.wifi_off_rounded, size: 14, color: Color(0xFFD97706)),
          SizedBox(width: 6),
          Text(
            'Chế độ Offline — Dữ liệu sẽ được đồng bộ khi có mạng',
            style: TextStyle(
              fontSize: 12,
              fontWeight: FontWeight.w500,
              color: Color(0xFF92400E),
            ),
          ),
        ],
      ),
    );
  }
}

class _LoadingView extends StatelessWidget {
  const _LoadingView();

  @override
  Widget build(BuildContext context) {
    return ListView.separated(
      padding: const EdgeInsets.all(AppSpacing.md),
      itemCount: 8,
      separatorBuilder: (_, __) => const SizedBox(height: AppSpacing.sm),
      itemBuilder: (_, __) => const _SkeletonCard(),
    );
  }
}

class _SkeletonCard extends StatelessWidget {
  const _SkeletonCard();

  @override
  Widget build(BuildContext context) {
    return Container(
      height: 72,
      decoration: BoxDecoration(
        color: const Color(0xFFE5E7EB),
        borderRadius: BorderRadius.circular(AppSpacing.cardRadius),
      ),
    );
  }
}

class _ErrorView extends StatelessWidget {
  final String message;
  final VoidCallback onRetry;

  const _ErrorView({required this.message, required this.onRetry});

  @override
  Widget build(BuildContext context) {
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(AppSpacing.xl),
        child: Column(
          mainAxisAlignment: MainAxisAlignment.center,
          children: [
            const Icon(Icons.cloud_off_rounded,
                size: 64, color: AppColors.absentBorder),
            const SizedBox(height: AppSpacing.md),
            Text(
              'Không tải được danh sách',
              style: Theme.of(context).textTheme.titleMedium,
              textAlign: TextAlign.center,
            ),
            const SizedBox(height: AppSpacing.sm),
            Text(message,
                style: Theme.of(context).textTheme.bodyMedium,
                textAlign: TextAlign.center),
            const SizedBox(height: AppSpacing.lg),
            ElevatedButton.icon(
              onPressed: onRetry,
              icon: const Icon(Icons.refresh_rounded),
              label: const Text('Thử lại'),
            ),
          ],
        ),
      ),
    );
  }
}

class _InitialView extends StatelessWidget {
  const _InitialView();

  @override
  Widget build(BuildContext context) {
    return const Center(child: CircularProgressIndicator());
  }
}
