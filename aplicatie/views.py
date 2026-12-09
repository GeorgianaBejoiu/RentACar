
from django.contrib.auth import login, logout
from django.contrib.auth.forms import AuthenticationForm
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import (
    HttpResponseForbidden,
    HttpResponseServerError,
    JsonResponse,
    HttpResponse,
)
from django.contrib.auth.models import User
from django.db import transaction
from django.db.models import Q
from django.contrib.sitemaps import Sitemap
from django.urls import reverse
from django.utils import timezone
from django.conf import settings
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt

from decimal import Decimal
from math import ceil

import stripe

from .forms import InregistrareClientForm, SolicitareInchiriereForm
from .models import (
    Persoana,
    Client,
    Angajat,
    Masina,
    Marca,
    Tip,
    Clasa,
    MasinaFavorite,
    Inchiriere,
    Plata,
)


def obtine_client_autentificat(request):
    try:
        persoana = request.user.persoana

        if persoana.tip_persoana != 'Client':
            return None

        return persoana.client

    except (Persoana.DoesNotExist, Client.DoesNotExist):
        return None


def login_client(request):
    form = AuthenticationForm(
        request,
        data=request.POST if request.method == 'POST' else None
    )

    if request.method == 'POST' and form.is_valid():
        utilizator = form.get_user()

        # Administrator
        if utilizator.is_staff:
            login(request, utilizator)
            return redirect('admin:index')

        # Verificăm persoana asociată contului
        try:
            persoana = utilizator.persoana

        except Persoana.DoesNotExist:
            form.add_error(
                None,
                'Acest cont nu este asociat unei persoane.'
            )

        else:
            # Angajat
            if persoana.tip_persoana == 'Angajat':
                try:
                    persoana.angajat
                except Angajat.DoesNotExist:
                    form.add_error(
                        None,
                        'Contul nu are un profil de angajat.'
                    )
                else:
                    login(request, utilizator)
                    return redirect('panou_angajat')

            # Client
            elif persoana.tip_persoana == 'Client':
                try:
                    persoana.client
                except Client.DoesNotExist:
                    form.add_error(
                        None,
                        'Contul nu are un profil de client.'
                    )
                else:
                    login(request, utilizator)
                    return redirect('lista_masini')

    return render(
        request,
        'aplicatie/login.html',
        {'form': form}
    )


@login_required(login_url='login_client')
def client_home(request):
    client = obtine_client_autentificat(request)

    if client is None:
        return HttpResponseForbidden(
            'Nu ai permisiunea de a accesa pagina clientului.'
        )

    return render(request, 'aplicatie/client_home.html')


def logout_client(request):
    logout(request)
    return redirect('login_client')


def lista_masini(request):
    #initializare variabile
    masini_favorite_ids = set()
    nume_client = ''

    if request.user.is_authenticated:
        client = obtine_client_autentificat(request)

        if client is not None:
            persoana = request.user.persoana
        #luam id-ul clientului pt a lua doar masinile favorite asociate contului respectiv
            masini_favorite_ids = set(
                MasinaFavorite.objects.filter(
                    id_client=client
                ).values_list('id_masina_id', flat=True)
            )

            nume_client = persoana.prenume + ' ' + persoana.nume

    masini = Masina.objects.filter(status='Disponibila')

    cautare = request.GET.get('q', '')

    if cautare:
        masini = masini.filter(
            Q(model__icontains=cautare) |
            Q(marca__marca__icontains=cautare)
        )

    marca_selectata = request.GET.get('marca')
    tip_selectat = request.GET.get('tip')
    clasa_selectata = request.GET.get('clasa')

    if marca_selectata:
        masini = masini.filter(marca__id_marca=marca_selectata)

    if tip_selectat:
        masini = masini.filter(tip__id_tip=tip_selectat)

    if clasa_selectata:
        masini = masini.filter(clasa__id_clasa=clasa_selectata)

    marci = Marca.objects.all()
    tipuri = Tip.objects.all()
    clase = Clasa.objects.all()

    return render(request, 'aplicatie/masini.html', {
        'masini': masini,
        'masini_favorite_ids': masini_favorite_ids,
        'marci': marci,
        'tipuri': tipuri,
        'clase': clase,
        'marca_selectata': marca_selectata,
        'tip_selectat': tip_selectat,
        'clasa_selectata': clasa_selectata,
        'nume_client': nume_client,
    })


def detalii_masina(request, slug):
    masina = get_object_or_404(
        Masina,
        slug=slug,
        status='Disponibila'
    )

    return render(
        request,
        'aplicatie/detalii_masina.html',
        {'masina': masina}
    )


def redirectionare_masina(request, id_masina):
    masina = get_object_or_404(
        Masina,
        id_masina=id_masina
    )

    return redirect(
        'detalii_masina',
        slug=masina.slug,
        permanent=True
    )


def inregistrare_client(request):
    form = InregistrareClientForm(request.POST or None)

    if request.method == 'POST' and form.is_valid():
        #grupeaza operatiile asupra bazei de date intr-o singura tranzactie
        with transaction.atomic():
            utilizator = User.objects.create_user(
                username=form.cleaned_data['username'],
                password=form.cleaned_data['password1']
            )

            persoana = Persoana.objects.create(
                nume=form.cleaned_data['nume'],
                prenume=form.cleaned_data['prenume'],
                telefon=form.cleaned_data['telefon'],
                email=form.cleaned_data['email'],
                adresa=form.cleaned_data['adresa'],
                tip_persoana='Client',
                utilizator=utilizator
            )

            Client.objects.create(
                id_persoana=persoana
            )

        login(request, utilizator)
        return redirect('lista_masini')

    return render(
        request,
        'aplicatie/inregistrare.html',
        {'form': form}
    )


@login_required(login_url='login_client')
def toggle_favorit(request, id_masina):
    if request.method != 'POST':
        return JsonResponse(
            {
                'success': False,
                'error': 'Metoda nu este permisă.'
            },
            status=405
        )

    client = obtine_client_autentificat(request)

    if client is None:
        return JsonResponse(
            {
                'success': False,
                'error': 'Nu ai permisiunea.'
            },
            status=403
        )

    masina = get_object_or_404(
        Masina,
        id_masina=id_masina
    )

    favorit, creat = MasinaFavorite.objects.get_or_create(
        id_client=client,
        id_masina=masina
    )

    if creat:
        este_favorita = True
    else:
        favorit.delete()
        este_favorita = False

    return JsonResponse({
        'success': True,
        'este_favorita': este_favorita
    })


@login_required(login_url='login_client')
def lista_favorite(request):
    client = obtine_client_autentificat(request)

    if client is None:
        return HttpResponseForbidden(
            'Nu ai permisiunea de a accesa această pagină.'
        )

    favorite = MasinaFavorite.objects.filter(
        id_client=client
    ).select_related(
        'id_masina',
        'id_masina__marca',
        'id_masina__tip',
        'id_masina__clasa'
    )

    return render(request, 'aplicatie/favorite.html', {
        'favorite': favorite
    })


# Generează URL-urile mașinilor în sitemap
class MasiniSitemap(Sitemap):
    changefreq = 'weekly'
    priority = 0.8

    def items(self):
        return Masina.objects.filter(status='Disponibila')

#genereaza adreasa URL pt fiecare masina
    def location(self, obj):
        return reverse(
            'detalii_masina',
            kwargs={'slug': obj.slug}
        )


# Generează URL-urile paginilor generale
class PaginiSitemap(Sitemap):
    priority = 1.0
    changefreq = 'weekly'

    #listă cu numele rutelor care vor fi incluse în sitemap
    def items(self):
        return ['home', 'lista_masini']

    #generează adresa URL pentru fiecare element primit din items()
    def location(self, item):
        return reverse(item)


@login_required(login_url='login_client')
def solicitare_inchiriere(request, slug):
    client = obtine_client_autentificat(request)

    if client is None:
        return HttpResponseForbidden(
            'Doar clienții pot solicita o închiriere.'
        )

    masina = get_object_or_404(
        Masina,
        slug=slug,
        status='Disponibila'
    )

    form = SolicitareInchiriereForm(request.POST or None)

    if request.method == 'POST' and form.is_valid():
        data_inceput = form.cleaned_data['data_inceput']
        data_sfarsit = form.cleaned_data['data_sfarsit']

    #verf daca se vrea ca o masina sa fie inchirita intr-o perioda selectata de alt client, aceeasi masina 
        inchiriere_existenta = Inchiriere.objects.filter(
            id_masina=masina,
            status='Confirmata',
            data_inceput__lt=data_sfarsit,
            data_sfarsit__gt=data_inceput
        ).exists()

        if inchiriere_existenta:
            form.add_error(
                None,
                'Mașina nu este disponibilă în perioada selectată. '
                'Te rugăm să alegi un alt interval.'
            )
        else:
            Inchiriere.objects.create(
                id_client=client,
                id_masina=masina,
                data_inceput=data_inceput,
                data_sfarsit=data_sfarsit
            )

            return render(
                request,
                'aplicatie/confirmare_solicitare.html'
            )

    return render(
        request,
        'aplicatie/solicitare_inchiriere.html',
        {
            'form': form,
            'masina': masina
        }
    )


@login_required(login_url='login_client')
def solicitarile_mele(request):
    client = obtine_client_autentificat(request)

    if client is None:
        return HttpResponseForbidden(
            'Doar clienții pot vedea solicitările.'
        )

    inchirieri_platite = Plata.objects.filter(
        id_inchiriere__id_client=client,
        status='Platita'
    ).values_list('id_inchiriere_id', flat=True)

#solicitarile pt clientul respectiv
    solicitari = Inchiriere.objects.filter(
        id_client=client
    ).exclude(
        id_inchiriere__in=inchirieri_platite
    ).exclude(
        status='Anulata'
        #interogare, informatii despre masina si solicitare
    ).select_related(
        'id_masina'
    ).order_by('-data_inceput')

    for solicitare in solicitari:
        solicitare.plata = Plata.objects.filter(
            id_inchiriere=solicitare
        ).order_by('-id_plata').first()

        if solicitare.status == 'Confirmata':
            solicitare.suma_plata = calculeaza_suma_inchirierii(
                solicitare
            )

    return render(
        request,
        'aplicatie/solicitarile_mele.html',
        {'solicitari': solicitari}
    )
@login_required(login_url='login_client')
def istoric_inchirieri(request):
    client = obtine_client_autentificat(request)

    if client is None:
        return HttpResponseForbidden(
            'Doar clienții pot vedea istoricul închirierilor.'
        )
#preia platiile cu statusul platita si anulata
    plati = Plata.objects.filter(
        id_inchiriere__id_client=client,
        status='Platita'
    ).select_related(
        'id_inchiriere',
        'id_inchiriere__id_masina'
    ).order_by('-data_platii')

    solicitari_anulate = Inchiriere.objects.filter(
        id_client=client,
        status='Anulata'
    ).select_related(
        'id_masina'
    ).order_by('-data_inceput')

    return render(
        request,
        'aplicatie/istoric_inchirieri.html',
        {
            'plati': plati,
            'solicitari_anulate': solicitari_anulate,
        }
    )
def calculeaza_suma_inchirierii(inchiriere):
    durata = (
        inchiriere.data_sfarsit - inchiriere.data_inceput
    )

    numar_ore = ceil(durata.total_seconds() / 3600)

    pret_pe_ora = inchiriere.id_masina.pret_ora

    suma = pret_pe_ora * Decimal(numar_ore)

    return suma.quantize(Decimal('0.01'))


@login_required(login_url='login_client')
@require_POST
def initiaza_plata(request, id_inchiriere):
    client = obtine_client_autentificat(request)

    if client is None:
        return HttpResponseForbidden(
            'Doar clienții pot efectua plăți.'
        )

    #identifica inchirierea
    inchiriere = get_object_or_404(
        Inchiriere,
        id_inchiriere=id_inchiriere,
        id_client=client
    )

    if inchiriere.status != 'Confirmata':
        return HttpResponseForbidden(
            'Poți plăti doar închirierile confirmate.'
        )

    if not settings.STRIPE_SECRET_KEY:
        return HttpResponseServerError(
            'Serviciul de plată nu este configurat.'
        )

    stripe.api_key = settings.STRIPE_SECRET_KEY

#verf daca inchirierea este deja platita
    plata = Plata.objects.filter(
        id_inchiriere=inchiriere,
        status='Platita'
    ).first()

    if plata:
        return redirect('istoric_inchirieri')

    suma = calculeaza_suma_inchirierii(inchiriere)

#verf daca exista deja o plata in asteptare
    plata = Plata.objects.filter(
        id_inchiriere=inchiriere,
        status='In asteptare'
    ).order_by('-id_plata').first()
#verf daca plata are deja o sesiune stripe
    if plata and plata.stripe_checkout_session_id:
        try:
            #se verf sesiunea existeanta
            sesiune_existenta = stripe.checkout.Session.retrieve(
                plata.stripe_checkout_session_id
            )
            #sesiune existeanta
            if sesiune_existenta.status == 'open':
                return redirect(sesiune_existenta.url)
            #sesiune completa, verf daca este platita
            if sesiune_existenta.status == 'complete':
                if sesiune_existenta.payment_status == 'paid':
                    if (
                        sesiune_existenta.amount_total != int(plata.suma * 100)
                        or sesiune_existenta.currency != 'ron'
                    ):
                        return HttpResponseServerError(
                            'Suma sau moneda plății nu corespunde.'
                        )

                    plata.status = 'Platita'
                    plata.data_platii = timezone.now()
                    plata.stripe_payment_intent_id = (
                        sesiune_existenta.payment_intent
                    )
                    plata.save(update_fields=[
                        'status',
                        'data_platii',
                        'stripe_payment_intent_id'
                    ])

                    return redirect('istoric_inchirieri')

                return HttpResponse(
                    'Sesiunea este finalizată, dar plata nu este confirmată.',
                    status=400
                )

        except stripe.StripeError as e:
            print(
                f'Eroare Stripe: {type(e).__name__}: {e}'
            )
            return HttpResponseServerError(
                'Nu am putut verifica plata.'
            )

    if plata is None:
        plata = Plata.objects.create(
            id_inchiriere=inchiriere,
            suma=suma,
            status='In asteptare'
        )
    else:
        plata.suma = suma
        plata.save(update_fields=['suma'])

    try:
        #creeaza sesiunea de plata stripe
        sesiune = stripe.checkout.Session.create(
            allowed_payment_method_types=['card'],
            #se stabilesc detasliile produsului
            line_items=[{
                'price_data': {
                    'currency': 'ron',
                    'product_data': {
                        'name': (
                            f'Închiriere {inchiriere.id_masina.marca} '
                            f'{inchiriere.id_masina.model}'
                        ),
                    },
                    'unit_amount': int(suma * 100),
                },
                'quantity': 1,
            }],
            mode='payment',
            #pagina succes
            success_url=(
                request.build_absolute_uri(
                    reverse('plata_succes')
                ) + '?session_id={CHECKOUT_SESSION_ID}'
            ),
            cancel_url=request.build_absolute_uri(
                reverse('plata_anulata')
            ),
            #se trimite catre stripe identificatorii înregistrării de plată și ai închirierii pt identificarea in baza de date
            client_reference_id=str(plata.id_plata),
            metadata={
                'plata_id': str(plata.id_plata),
                'inchiriere_id': str(inchiriere.id_inchiriere),
            },
        )

        #se salveaza sesiunea in baza de date
        plata.stripe_checkout_session_id = sesiune.id
        plata.save(update_fields=['stripe_checkout_session_id'])

        return redirect(sesiune.url)

    except stripe.StripeError as e:
        print(
            f'Eroare Stripe la crearea sesiunii: '
            f'{type(e).__name__}: {e}'
        )
        return HttpResponseServerError(
            'Nu am putut iniția plata. Te rugăm să încerci din nou.'
        )


@login_required(login_url='login_client')
def plata_succes(request):
    session_id = request.GET.get('session_id')

    if not session_id:
        return HttpResponse(
            'Lipsește identificatorul sesiunii de plată.',
            status=400
        )

    if not settings.STRIPE_SECRET_KEY:
        return HttpResponseServerError(
            'Serviciul de plată nu este configurat.'
        )

    stripe.api_key = settings.STRIPE_SECRET_KEY

#recupereaza sesiunea de plata
    try:
        sesiune = stripe.checkout.Session.retrieve(session_id)
    except stripe.StripeError as e:
        print(f'Eroare Stripe la verificarea plății: {e}')
        return HttpResponseServerError(
            'Nu am putut verifica plata.'
        )

    if sesiune.status != 'complete' or sesiune.payment_status != 'paid':
        return render(
            request,
            'aplicatie/plata_succes.html',
            {'plata_confirmata': False}
        )

    sesiune = sesiune.to_dict()

#se extrag date despre plata
    metadata = sesiune.get('metadata') or {}
    plata_id = metadata.get('plata_id')

    if not plata_id:
        return HttpResponse(
            'Nu am putut identifica plata.',
            status=400
        )

    client = obtine_client_autentificat(request)

    if client is None:
        return HttpResponseForbidden(
            'Nu ai permisiunea de a accesa această plată.'
        )

    try:
        with transaction.atomic():
            #identifica plata si blocheaza inregistrarea
            plata = Plata.objects.select_for_update().get(
                id_plata=plata_id,
                stripe_checkout_session_id=session_id,
                id_inchiriere__id_client=client
            )

            if (
                sesiune.get('amount_total') != int(plata.suma * 100)
                or sesiune.get('currency') != 'ron'
            ):
                return HttpResponse(
                    'Suma sau moneda plății nu corespunde.',
                    status=400
                )

            if plata.status != 'Platita':
                plata.status = 'Platita'
                plata.data_platii = timezone.now()
                plata.stripe_payment_intent_id = (
                    sesiune.get('payment_intent')
                )
                plata.save(update_fields=[
                    'status',
                    'data_platii',
                    'stripe_payment_intent_id'
                ])

    except Plata.DoesNotExist:
        return HttpResponse(
            'Plata nu a fost găsită pentru această închiriere.',
            status=404
        )

    return redirect('istoric_inchirieri')


@login_required(login_url='login_client')
def plata_anulata(request):
    client = obtine_client_autentificat(request)

    if client is None:
        return HttpResponseForbidden(
            'Doar clienții pot accesa această pagină.'
        )

    return render(
        request,
        'aplicatie/plata_anulata.html'
    )

#confirmarea platilor de la server la server
@csrf_exempt
@require_POST
def webhook_stripe(request):
    # Preluăm cheia secretă folosită pentru verificarea semnăturii webhook-ului
    webhook_secret = getattr(settings, 'STRIPE_WEBHOOK_SECRET', None)

    if not webhook_secret:
        return HttpResponse('Webhook-ul nu este configurat.', status=500)

    payload = request.body
    semnatura = request.headers.get('Stripe-Signature')

    # Verificăm semnătura și construim obiectul eveniment Stripe.
    try:
        eveniment = stripe.Webhook.construct_event(
            payload,
            semnatura,
            webhook_secret
        )
    except (ValueError, stripe.SignatureVerificationError):
        return HttpResponse('Semnătură invalidă.', status=400)

    #Procesăm doar evenimentele care indică finalizarea sesiunii  sau confirmarea unei plăți
    if eveniment['type'] not in [
        'checkout.session.completed',
        'checkout.session.async_payment_succeeded'
    ]:
        return HttpResponse(
            'Eveniment ignorat.',
            status=200
        )

    #Extragem sesiunea de plată din datele evenimentului
    sesiune = eveniment['data']['object']

    # Convertim obiectul Stripe într-un dicționar Python
    if hasattr(sesiune, 'to_dict_recursive'):
        sesiune = sesiune.to_dict_recursive()
    else:
        sesiune = dict(sesiune)

    if sesiune.get('payment_status') != 'paid':
        return HttpResponse(
            'Plata nu este confirmată.',
            status=200
        )

    # Preluăm metadatele sesiunii si Extragem ID-ul plății din metadate
    metadata = sesiune.get('metadata') or {}
    plata_id = metadata.get('plata_id')

    if not plata_id:
        return HttpResponse(
            'ID-ul plății lipsește.',
            status=400
        )

    try:
        with transaction.atomic():
            # select_for_update() blochează temporar înregistrarea pentru a preveni actualizările simultane necontrolate
            plata = Plata.objects.select_for_update().get(
                id_plata=plata_id,
                stripe_checkout_session_id=sesiune['id']
            )

            # Calculăm suma în bani pentru a o compara cu suma Stripe
            suma_centime = int(plata.suma * 100)

            if (
                sesiune.get('amount_total') != suma_centime
                or sesiune.get('currency') != 'ron'
            ):
                return HttpResponse(
                    'Suma sau moneda nu corespunde.',
                    status=400
                )

            if plata.status != 'Platita':
                plata.status = 'Platita'
                plata.data_platii = timezone.now()
                plata.stripe_payment_intent_id = sesiune.get(
                    'payment_intent'
                )
                plata.save(update_fields=[
                    'status',
                    'data_platii',
                    'stripe_payment_intent_id'
                ])

    except Plata.DoesNotExist:
        return HttpResponse(
            'Plata nu a fost găsită.',
            status=404
        )

    return HttpResponse(
        'Plata confirmată.',
        status=200
    )


@login_required(login_url='login_client')
def panou_angajat(request):
    try:
        persoana = request.user.persoana

        if persoana.tip_persoana != 'Angajat':
            return HttpResponseForbidden(
                'Nu ai permisiunea de a accesa această pagină.'
            )

        angajat = persoana.angajat

    except (Persoana.DoesNotExist, Angajat.DoesNotExist):
        return HttpResponseForbidden(
            'Contul nu este asociat unui angajat.'
        )

    return render(
        request,
        'aplicatie/panou_angajat.html',
        {
            'angajat': angajat,
        }
    )


@login_required(login_url='login_client')
def angajat_inchirieri(request):
    try:
        persoana = request.user.persoana

        if persoana.tip_persoana != 'Angajat':
            return HttpResponseForbidden('Nu ai permisiunea.')

        persoana.angajat

    except (Persoana.DoesNotExist, Angajat.DoesNotExist):
        return HttpResponseForbidden(
            'Contul nu este asociat unui angajat.'
        )

    inchirieri = Inchiriere.objects.select_related(
        'id_client',
        'id_client__id_persoana',
        'id_masina'
    ).order_by('-data_inceput')

    return render(
        request,
        'aplicatie/angajat_inchirieri.html',
        {
            'inchirieri': inchirieri,
        }
    )


@login_required(login_url='login_client')
def angajat_plati(request):
    try:
        persoana = request.user.persoana

        if persoana.tip_persoana != 'Angajat':
            return HttpResponseForbidden('Nu ai permisiunea.')

        persoana.angajat

    except (Persoana.DoesNotExist, Angajat.DoesNotExist):
        return HttpResponseForbidden(
            'Contul nu este asociat unui angajat.'
        )

    plati = Plata.objects.select_related(
        'id_inchiriere',
        'id_inchiriere__id_client',
        'id_inchiriere__id_client__id_persoana',
        'id_inchiriere__id_masina'
    ).order_by('-id_plata')

    return render(
        request,
        'aplicatie/angajat_plati.html',
        {
            'plati': plati,
        }
    )
