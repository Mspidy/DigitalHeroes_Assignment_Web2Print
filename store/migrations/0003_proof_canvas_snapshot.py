from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [('store', '0002_production_proof_version')]
    operations = [
        migrations.AddField(
            model_name='proof',
            name='canvas_json',
            field=models.JSONField(blank=True, default=dict),
        ),
    ]
