import 'package:flutter/material.dart';
import '../../../../core/theme/app_theme.dart';
import '../../domain/entities/student.dart';

class StudentCard extends StatelessWidget {
  final Student student;
  final VoidCallback onMarkPresent;
  final VoidCallback onMarkAbsent;

  const StudentCard({
    super.key,
    required this.student,
    required this.onMarkPresent,
    required this.onMarkAbsent,
  });

  @override
  Widget build(BuildContext context) {
    final isPresent = student.isPresent;
    final theme = Theme.of(context);

    return AnimatedContainer(
      duration: const Duration(milliseconds: 250),
      curve: Curves.easeOutCubic,
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(AppSpacing.cardRadius),
        border: Border.all(
          color: isPresent ? AppColors.presentBorder : AppColors.absentBorder,
          width: isPresent ? 2.0 : 1.0,
        ),
        boxShadow: [
          BoxShadow(
            color: isPresent
                ? AppColors.presentBorder.withOpacity(0.12)
                : AppColors.cardShadow,
            blurRadius: 8,
            offset: const Offset(0, 2),
          ),
        ],
      ),
      child: Material(
        color: Colors.transparent,
        borderRadius: BorderRadius.circular(AppSpacing.cardRadius),
        child: InkWell(
          borderRadius: BorderRadius.circular(AppSpacing.cardRadius),
          onTap: isPresent ? onMarkAbsent : onMarkPresent,
          child: Padding(
            padding: const EdgeInsets.symmetric(
              horizontal: AppSpacing.md,
              vertical: AppSpacing.sm + 4,
            ),
            child: Row(
              children: [
                // ── Avatar ────────────────────────────────────────────────────
                _StudentAvatar(
                  name: student.name,
                  isPresent: isPresent,
                ),
                const SizedBox(width: AppSpacing.md),

                // ── Info ──────────────────────────────────────────────────────
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        student.name,
                        style: theme.textTheme.bodyLarge?.copyWith(
                          fontWeight: FontWeight.w600,
                        ),
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                      ),
                      const SizedBox(height: 2),
                      Row(
                        children: [
                          Icon(
                            Icons.badge_outlined,
                            size: 12,
                            color: theme.textTheme.bodyMedium?.color,
                          ),
                          const SizedBox(width: 4),
                          Text(
                            student.studentCode,
                            style: theme.textTheme.bodyMedium,
                          ),
                        ],
                      ),
                    ],
                  ),
                ),

                // ── Status Chip ───────────────────────────────────────────────
                _StatusChip(isPresent: isPresent),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

// ── Sub-widget: Avatar ─────────────────────────────────────────────────────────
class _StudentAvatar extends StatelessWidget {
  final String name;
  final bool isPresent;

  const _StudentAvatar({required this.name, required this.isPresent});

  String get _initials {
    final parts = name.trim().split(' ');
    if (parts.length >= 2) {
      return '${parts.first[0]}${parts.last[0]}'.toUpperCase();
    }
    return name.isNotEmpty ? name[0].toUpperCase() : '?';
  }

  @override
  Widget build(BuildContext context) {
    return Stack(
      clipBehavior: Clip.none,
      children: [
        CircleAvatar(
          radius: 24,
          backgroundColor: isPresent
              ? AppColors.secondaryContainer
              : const Color(0xFFE5E7EB),
          child: Text(
            _initials,
            style: TextStyle(
              fontSize: 15,
              fontWeight: FontWeight.w700,
              color: isPresent ? AppColors.secondary : const Color(0xFF6B7280),
            ),
          ),
        ),
        // Badge trạng thái ở góc dưới-phải avatar
        Positioned(
          bottom: -2,
          right: -2,
          child: AnimatedSwitcher(
            duration: const Duration(milliseconds: 200),
            child: CircleAvatar(
              key: ValueKey(isPresent),
              radius: 8,
              backgroundColor: Colors.white,
              child: CircleAvatar(
                radius: 6,
                backgroundColor: isPresent
                    ? AppColors.presentBorder
                    : AppColors.absentBorder,
                child: Icon(
                  isPresent ? Icons.check : Icons.remove,
                  size: 8,
                  color: Colors.white,
                ),
              ),
            ),
          ),
        ),
      ],
    );
  }
}

// ── Sub-widget: Status Chip ────────────────────────────────────────────────────
class _StatusChip extends StatelessWidget {
  final bool isPresent;

  const _StatusChip({required this.isPresent});

  @override
  Widget build(BuildContext context) {
    return AnimatedSwitcher(
      duration: const Duration(milliseconds: 200),
      child: Container(
        key: ValueKey(isPresent),
        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
        decoration: BoxDecoration(
          color: isPresent
              ? AppColors.secondaryContainer
              : AppColors.errorContainer,
          borderRadius: BorderRadius.circular(20),
        ),
        child: Text(
          isPresent ? 'Có mặt' : 'Vắng',
          style: TextStyle(
            fontSize: 11,
            fontWeight: FontWeight.w700,
            color: isPresent ? AppColors.secondary : AppColors.error,
            letterSpacing: 0.2,
          ),
        ),
      ),
    );
  }
}
