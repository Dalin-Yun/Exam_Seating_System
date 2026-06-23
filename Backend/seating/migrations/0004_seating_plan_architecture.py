import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('seating', '0003_systemconfiguration_activitylog'),
    ]

    operations = [
        # Clear existing seat-assignment data first - the table structure is
        # changing significantly (hall-based -> plan-based). Confirmed with
        # the project owner that this is disposable test data, not real
        # exam records, before writing this migration.
        migrations.RunSQL(
            sql="DELETE FROM seating_seatingarrangement;",
            reverse_sql=migrations.RunSQL.noop,
        ),

        migrations.AddField(
            model_name='systemconfiguration',
            name='seating_plan_active_days',
            field=models.PositiveIntegerField(
                default=7,
                help_text="Number of days a generated seating plan stays visible in dropdowns/views. "
                          "After this, it's hidden from everyone's interface but the data stays in the database permanently."
            ),
        ),

        migrations.AlterUniqueTogether(
            name='seatingarrangement',
            unique_together=set(),
        ),

        migrations.RemoveField(
            model_name='seatingarrangement',
            name='hall',
        ),
        migrations.RemoveField(
            model_name='seatingarrangement',
            name='student',
        ),

        migrations.CreateModel(
            name='SeatingPlan',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('subject', models.CharField(max_length=100)),
                ('generated_at', models.DateTimeField(auto_now_add=True)),
                ('generated_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to=settings.AUTH_USER_MODEL)),
                ('hall', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='seating_plans', to='seating.examhall')),
            ],
            options={
                'ordering': ['-generated_at'],
            },
        ),

        migrations.AddField(
            model_name='seatingarrangement',
            name='plan',
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='seats', to='seating.seatingplan'),
        ),
        migrations.AddField(
            model_name='seatingarrangement',
            name='student',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, to='seating.student'),
        ),

        migrations.AlterUniqueTogether(
            name='seatingarrangement',
            unique_together={('plan', 'row_index', 'column_index')},
        ),
    ]
