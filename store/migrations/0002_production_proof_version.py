from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [('store', '0001_initial')]
    operations = [
        migrations.AddField(
            model_name='order',
            name='production_proof_version',
            field=models.PositiveIntegerField(default=0),
        ),
    ]
