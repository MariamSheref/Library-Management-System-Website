import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


OLD_CHOICES = {
    'novels': 'Novels',
    'personal_development': 'Personal Development',
    'programming': 'Programming',
}


def create_categories_and_link_books(apps, schema_editor):
    Book = apps.get_model('library', 'Book')
    Category = apps.get_model('library', 'Category')

    mapping = {}
    for slug, display_name in OLD_CHOICES.items():
        cat, _ = Category.objects.get_or_create(slug=slug, defaults={'name': display_name})
        mapping[slug] = cat

    for book in Book.objects.all():
        old_value = book.category_old
        cat = mapping.get(old_value)
        if cat is None and old_value:
            cat, _ = Category.objects.get_or_create(
                slug=old_value, defaults={'name': old_value.replace('_', ' ').title()}
            )
        book.category = cat
        book.save(update_fields=['category'])


def reverse_noop(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('library', '0006_merge_20260806_0123'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='Category',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=100, unique=True)),
                ('slug', models.SlugField(blank=True, max_length=100, unique=True)),
            ],
            options={
                'verbose_name_plural': 'Categories',
                'ordering': ['name'],
            },
        ),
        migrations.CreateModel(
            name='Waitlist',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('book', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='waitlist_entries', to='library.book')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='waitlist_entries', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'ordering': ['created_at'],
                'unique_together': {('user', 'book')},
            },
        ),
        migrations.AddField(
            model_name='borrowrecord',
            name='price',
            field=models.DecimalField(decimal_places=2, default=0, max_digits=6),
        ),
        migrations.RenameField(
            model_name='book',
            old_name='category',
            new_name='category_old',
        ),
        migrations.AddField(
            model_name='book',
            name='category',
            field=models.ForeignKey(
                blank=True, null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='books', to='library.category',
            ),
        ),
        migrations.RunPython(create_categories_and_link_books, reverse_noop),
        migrations.RemoveField(
            model_name='book',
            name='category_old',
        ),
    ]