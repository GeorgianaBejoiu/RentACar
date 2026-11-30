
document.addEventListener('DOMContentLoaded', function () {
    const formularePlata = document.querySelectorAll('.formular-plata');

    formularePlata.forEach(function (formular) {
        formular.addEventListener('submit', function () {
            const buton = formular.querySelector('button');

            buton.disabled = true;
            buton.innerHTML = 'Se redirecționează către Stripe...';
        });
    });
});
