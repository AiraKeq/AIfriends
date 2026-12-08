from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ('web', '0026_friend_session_summary_knowledgedocument_is_active_and_more'),
    ]
    operations = [
        migrations.AddField(model_name='friend', name='summary_revision', field=models.PositiveBigIntegerField(default=0)),
        migrations.AddField(model_name='friend', name='summary_message_id', field=models.PositiveBigIntegerField(default=0)),
    ]
