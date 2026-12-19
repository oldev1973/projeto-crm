const quoteItems = document.getElementById("quote-items");
const quoteTotal = document.getElementById("quote-total");
const quoteTemplate = document.getElementById("quote-row-template");
const addQuoteRow = document.getElementById("add-quote-row");

if (quoteItems && quoteTotal && quoteTemplate && addQuoteRow) {
  const money = (cents) => {
    const whole = (cents / 100n).toLocaleString("pt-BR");
    const fraction = String(cents % 100n).padStart(2, "0");
    return `R$ ${whole},${fraction}`;
  };

  const refresh = () => {
    let total = 0n;
    const rows = quoteItems.querySelectorAll("[data-quote-row]");
    rows.forEach((row) => {
      const select = row.querySelector("[data-product-select]");
      const quantity = Number(row.querySelector("[data-quantity]").value);
      const price = BigInt(select.selectedOptions[0]?.dataset.price || 0);
      const subtotal = Number.isInteger(quantity) && quantity > 0 ? price * BigInt(quantity) : 0n;
      row.querySelector("[data-line-total]").textContent = money(subtotal);
      total += subtotal;
    });
    quoteTotal.textContent = money(total);
    addQuoteRow.disabled = rows.length >= 50;
  };

  addQuoteRow.addEventListener("click", () => {
    if (quoteItems.querySelectorAll("[data-quote-row]").length >= 50) return;
    quoteItems.appendChild(quoteTemplate.content.cloneNode(true));
    refresh();
  });
  quoteItems.addEventListener("input", refresh);
  quoteItems.addEventListener("change", refresh);
  quoteItems.addEventListener("click", (event) => {
    if (!event.target.matches("[data-remove-row]")) return;
    const rows = quoteItems.querySelectorAll("[data-quote-row]");
    if (rows.length > 1) {
      event.target.closest("[data-quote-row]").remove();
    } else {
      rows[0].querySelector("[data-product-select]").value = "";
      rows[0].querySelector("[data-quantity]").value = "1";
    }
    refresh();
  });
  refresh();
}
