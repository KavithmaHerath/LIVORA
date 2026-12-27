from django.db import migrations, models


def copy_existing_permissions(apps, schema_editor):
    ManagerPermission = apps.get_model(
        "dashboard",
        "ManagerPermission",
    )

    for permission in ManagerPermission.objects.all():
        permission.can_view_products = permission.can_manage_products
        permission.can_add_products = permission.can_manage_products
        permission.can_edit_products = permission.can_manage_products
        permission.can_delete_products = permission.can_manage_products

        permission.can_view_categories = permission.can_manage_categories
        permission.can_add_categories = permission.can_manage_categories
        permission.can_edit_categories = permission.can_manage_categories
        permission.can_delete_categories = permission.can_manage_categories

        permission.can_view_inventory = permission.can_manage_products
        permission.can_edit_inventory = permission.can_manage_products

        permission.can_view_orders = permission.can_manage_orders
        permission.can_edit_orders = permission.can_manage_orders

        permission.can_view_customers = permission.can_manage_customers
        permission.can_edit_customers = permission.can_manage_customers

        permission.can_view_inquiries = permission.can_manage_customers

        permission.save()


class Migration(migrations.Migration):

    dependencies = [
        ("dashboard", "0003_adminnotification"),
    ]

    operations = [
        migrations.AddField(
            model_name="managerpermission",
            name="can_view_products",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="managerpermission",
            name="can_add_products",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="managerpermission",
            name="can_edit_products",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="managerpermission",
            name="can_delete_products",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="managerpermission",
            name="can_view_categories",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="managerpermission",
            name="can_add_categories",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="managerpermission",
            name="can_edit_categories",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="managerpermission",
            name="can_delete_categories",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="managerpermission",
            name="can_view_inventory",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="managerpermission",
            name="can_edit_inventory",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="managerpermission",
            name="can_view_orders",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="managerpermission",
            name="can_edit_orders",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="managerpermission",
            name="can_view_customers",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="managerpermission",
            name="can_edit_customers",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="managerpermission",
            name="can_view_inquiries",
            field=models.BooleanField(default=False),
        ),
        migrations.RunPython(
            copy_existing_permissions,
            migrations.RunPython.noop,
        ),
    ]