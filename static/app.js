function odpriPopup(btn) {
  var group = btn.dataset.group;
  var value = btn.dataset.value;
  var overlay = document.getElementById('overlay');
  var popup = document.getElementById('popup');
  var list = document.getElementById('popup-list');
  var empty = document.getElementById('popup-empty');

  list.innerHTML = '';
  empty.style.display = 'none';
  document.getElementById('popup-title').textContent = 'Nalaganje…';

  fetch('/api/imeni?group=' + encodeURIComponent(group) + '&value=' + encodeURIComponent(value))
    .then(function (r) { return r.json(); })
    .then(function (d) {
      document.getElementById('popup-title').textContent = d.label;
      document.getElementById('popup-sub').textContent =
        (d.kategorija === 'dvorana' ? 'Dvorana (sejem / delavnica)' : 'Šola') +
        ' · število: ' + d.imeni.length;
      if (d.imeni.length === 0) { empty.style.display = 'block'; }
      d.imeni.forEach(function (n) {
        var li = document.createElement('li');
        li.textContent = n;
        list.appendChild(li);
      });
      overlay.classList.remove('hidden');
      popup.classList.remove('hidden');
    })
    .catch(function () {
      document.getElementById('popup-title').textContent = 'Napaka pri nalaganju.';
      overlay.classList.remove('hidden');
      popup.classList.remove('hidden');
    });
}

function zapriPopup() {
  document.getElementById('overlay').classList.add('hidden');
  document.getElementById('popup').classList.add('hidden');
}

document.getElementById('overlay').addEventListener('click', zapriPopup);
document.addEventListener('keydown', function (e) { if (e.key === 'Escape') zapriPopup(); });