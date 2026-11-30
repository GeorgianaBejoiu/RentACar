
from django.contrib import admin
from django import forms

from .models import (
    Persoana,
    Client,
    Angajat,
    Marca,
    Tip,
    Clasa,
    Masina,
    MasinaCombustibil,
    MasinaElectrica,
    MasinaHibrida,
    Inchiriere,
    AngajatInchiriere,
    Plata,
    Asigurare,
    Revizie,
    AreRevizii,
    MasinaFavorite
)


admin.site.register(Persoana)
admin.site.register(Client)
admin.site.register(Angajat)

admin.site.register(Marca)
admin.site.register(Tip)
admin.site.register(Clasa)


@admin.register(Masina)
class MasinaAdmin(admin.ModelAdmin):
    list_display = (
        'id_masina',
        'model',
        'nr_inmatriculare',
        'marca',
        'tip',
        'clasa',
        'pret_ora_ron',
        'status',
    )

    list_filter = ('status', 'marca', 'tip', 'clasa')

    search_fields = (
        'model',
        'nr_inmatriculare',
        'marca__marca',
    )

    @admin.display(description='Pret pe ora (RON)')
    def pret_ora_ron(self, obj):
        return f"{obj.pret_ora} RON/oră"


admin.site.register(MasinaCombustibil)
admin.site.register(MasinaElectrica)
admin.site.register(MasinaHibrida)


class InchiriereAdminForm(forms.ModelForm):

    class Meta:
        model = Inchiriere
        fields = '__all__'

    def clean(self):
        cleaned_data = super().clean()

        status = cleaned_data.get('status')
        masina = cleaned_data.get('id_masina')
        data_inceput = cleaned_data.get('data_inceput')
        data_sfarsit = cleaned_data.get('data_sfarsit')

        if (
            status == 'Confirmata'
            and masina
            and data_inceput
            and data_sfarsit
        ):
            inchirieri_existente = Inchiriere.objects.filter(
                id_masina=masina,
                status='Confirmata',
                data_inceput__lt=data_sfarsit,
                data_sfarsit__gt=data_inceput
            )

            if self.instance.pk:
                inchirieri_existente = inchirieri_existente.exclude(
                    pk=self.instance.pk
                )

            if inchirieri_existente.exists():
                self.add_error(
                    'status',
                    'Nu poți confirma această solicitare deoarece '
                    'mașina este deja închiriată în perioada selectată.'
                )

        return cleaned_data


@admin.register(Inchiriere)
class InchiriereAdmin(admin.ModelAdmin):
    form = InchiriereAdminForm

    list_display = (
        'id_inchiriere',
        'id_client',
        'id_masina',
        'data_inceput',
        'data_sfarsit',
        'status',
    )

    list_filter = (
        'status',
        'data_inceput',
        'data_sfarsit',
    )

    search_fields = (
        'id_client__persoana__nume',
        'id_client__persoana__prenume',
        'id_masina__model',
        'id_masina__nr_inmatriculare',
    )

    ordering = ('-data_inceput',)


admin.site.register(AngajatInchiriere)
admin.site.register(Plata)
admin.site.register(Asigurare)
admin.site.register(Revizie)
admin.site.register(AreRevizii)
admin.site.register(MasinaFavorite)
