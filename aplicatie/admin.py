
from django.contrib import admin
from django import forms
from django.db import transaction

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


# FORMULAR PERSOANA
class PersoanaAdminForm(forms.ModelForm):

    functie = forms.CharField(
        max_length=100,
        required=False,
        label='Funcție'
    )

    salariu = forms.DecimalField(
        max_digits=10,
        decimal_places=2,
        required=False,
        min_value=0,
        label='Salariu'
    )

    class Meta:
        model = Persoana
        fields = '__all__'

 
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

# Verificăm dacă persoana are deja un ID în baza de date dacă are, înseamnă că edităm o înregistrare existentă.
        if self.instance.pk:
            angajat = Angajat.objects.filter(
                id_persoana=self.instance
            ).first()

            if angajat:
                self.fields['functie'].initial = angajat.functie
                self.fields['salariu'].initial = angajat.salariu

    def clean(self):
        cleaned_data = super().clean()

        tip_persoana = cleaned_data.get('tip_persoana')
        functie = cleaned_data.get('functie')
        salariu = cleaned_data.get('salariu')

        if tip_persoana == 'Angajat':
            if not functie:
                self.add_error(
                    'functie',
                    'Completează funcția angajatului.'
                )

            if salariu is None:
                self.add_error(
                    'salariu',
                    'Completează salariul angajatului.'
                )

        return cleaned_data


# ADMINISTRARE PERSOANA
@admin.register(Persoana)
class PersoanaAdmin(admin.ModelAdmin):

    form = PersoanaAdminForm

    list_display = (
        'id_persoana',
        'nume',
        'prenume',
        'email',
        'tip_persoana',
    )

    list_filter = ('tip_persoana',)

    search_fields = (
        'nume',
        'prenume',
        'email',
    )

    def save_model(self, request, obj, form, change):
        with transaction.atomic():
            super().save_model(request, obj, form, change)

            if obj.tip_persoana == 'Angajat':
                Angajat.objects.update_or_create(
                    id_persoana=obj,
                    defaults={
                        'functie': form.cleaned_data['functie'],
                        'salariu': form.cleaned_data['salariu'],
                    }
                )


admin.site.register(Client)
admin.site.register(Angajat)

admin.site.register(Marca)
admin.site.register(Tip)
admin.site.register(Clasa)


# ADMINISTRARE MASINI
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


# FORMULAR INCHIRIERE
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


# ADMINISTRARE INCHIRIERI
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


# ALTE MODELE
admin.site.register(AngajatInchiriere)
admin.site.register(Plata)
admin.site.register(Asigurare)
admin.site.register(Revizie)
admin.site.register(AreRevizii)
admin.site.register(MasinaFavorite)
