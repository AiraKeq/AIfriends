from django.db import migrations, models


def validate_existing_versions(apps, schema_editor):
    Document = apps.get_model('web', 'KnowledgeDocument')
    groups = Document.objects.exclude(version_group='')
    duplicate_version = groups.values('version_group', 'version').annotate(n=models.Count('id')).filter(n__gt=1).exists()
    duplicate_active = groups.filter(is_active=True).values('version_group').annotate(n=models.Count('id')).filter(n__gt=1).exists()
    if duplicate_version or duplicate_active:
        raise RuntimeError('知识库已有重复版本号或同组多个激活版本，请先核对记录后再迁移；迁移不会自动改写历史版本。')


class Migration(migrations.Migration):
    dependencies = [('web', '0027_friend_summary_revision')]
    operations = [
        migrations.RunPython(validate_existing_versions, migrations.RunPython.noop),
        migrations.AddConstraint(model_name='knowledgedocument', constraint=models.UniqueConstraint(
            fields=['version_group', 'version'], condition=~models.Q(version_group=''), name='kb_group_version_unique')),
        migrations.AddConstraint(model_name='knowledgedocument', constraint=models.UniqueConstraint(
            fields=['version_group'], condition=models.Q(is_active=True) & ~models.Q(version_group=''), name='kb_group_active_unique')),
    ]
