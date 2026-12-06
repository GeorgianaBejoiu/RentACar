
document.addEventListener('DOMContentLoaded', function () {
    //Gaseste formularele de plata
    const formularePlata = document.querySelectorAll('.formular-plata');

    formularePlata.forEach(function (formular) {
        //detecteaza trimiterea formularului
        formular.addEventListener('submit', function () {
            const buton = formular.querySelector('button');

            //dezactiveaza butonul, utilizatorul nu il mai poate apasa
            buton.disabled = true;
            buton.innerHTML = 'Se redirecționează către Stripe...';
        });
    });
});
