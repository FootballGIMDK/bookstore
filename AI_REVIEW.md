# AI Code Review

Для рев'ю взяв 3 найскладніші views з проєкту і попросив Claude зробити code review
(промпти в [AI_PROMPTS.md](AI_PROMPTS.md)). Нижче для кожного: оригінальний код,
що порадив AI, що я застосував, а що ні, і фінальний код.

---

## 1. `catalog/views.py` - `BookListView.get_queryset`

### Оригінальний код

```python
def get_queryset(self):
    books = Book.objects.select_related("category")

    q = self.request.GET.get("q", "").strip()
    if q:
        books = books.filter(Q(title__icontains=q) | Q(author__icontains=q))

    category = self.request.GET.get("category")
    if category:
        books = books.filter(category__slug=category)

    min_price = self.request.GET.get("min_price")
    if min_price:
        books = books.filter(price__gte=min_price)

    max_price = self.request.GET.get("max_price")
    if max_price:
        books = books.filter(price__lte=max_price)

    if self.request.GET.get("in_stock"):
        books = books.filter(stock__gt=0)

    sort = self.request.GET.get("sort")
    if sort in ["price", "-price", "title", "-created_at"]:
        books = books.order_by(sort)

    return books
```

### Рекомендації AI

1. **Баг:** `min_price` і `max_price` йдуть у `filter()` як є. Якщо в URL написати
   `?min_price=abc`, Django кидає `ValidationError` і сторінка падає з помилкою 500.
   Треба перетворювати значення в `Decimal` і ігнорувати неправильні.
2. Від'ємна ціна, `NaN` або `Infinity` теж не мають сенсу, їх краще відкидати.
3. Сортування через білий список (`if sort in [...]`) - це добре, бо не можна
   відсортувати по будь-якому полю.
4. `select_related("category")` прибирає N+1 запитів на сторінці списку - добре.
5. Можна було б винести фільтри в `django-filter` `FilterSet`.
6. Якщо сторінки не існує (`?page=999`), повертається 404. Можна показувати останню сторінку.

### Що застосував

- 1 і 2 - так, це реальний баг, перевірив: до виправлення `?min_price=abc` давав 500.
  Додав функцію `parse_price()` і тест `tests/test_review_fixes.py`.
- 3, 4 - нічого міняти не треба.
- 5 - ні, `django-filter` додам в ДЗ з REST API, а для одного view це зайва залежність.
- 6 - ні, 404 для неіснуючої сторінки це стандартна поведінка Django.

### Фінальний код

```python
def parse_price(value):
    """Перетворює ціну з GET параметра в Decimal. Якщо там не число - повертає None."""
    if not value:
        return None
    try:
        price = Decimal(value)
    except InvalidOperation:
        return None
    if not price.is_finite() or price < 0:
        return None
    return price


# у get_queryset:
    min_price = parse_price(self.request.GET.get("min_price"))
    if min_price is not None:
        books = books.filter(price__gte=min_price)

    max_price = parse_price(self.request.GET.get("max_price"))
    if max_price is not None:
        books = books.filter(price__lte=max_price)
```

---

## 2. `orders/views.py` - `order_create`

### Оригінальний код

```python
def order_create(request):
    cart = Cart(request)
    if len(cart) == 0:
        messages.info(request, _("Your cart is empty"))
        return redirect("catalog:book_list")

    if request.method == "POST":
        form = OrderCreateForm(request.POST)
        if form.is_valid():
            try:
                order = create_order(form, cart, request.user)
            except NotEnoughStock as error:
                messages.error(request, str(error))
                return redirect("cart:detail")

            cart.clear()
            send_order_created_email(order)
            request.session["order_id"] = order.id
            return redirect("orders:created", order_id=order.id)
    else:
        ...
```

### Рекомендації AI

1. **Проблема:** лист відправляється після того, як замовлення вже збережене. Якщо SMTP
   сервер недоступний, `send_mail` кидає виняток і користувач бачить помилку 500, хоча
   замовлення створене і склад зменшений. Він натисне ще раз і зробить друге замовлення.
   Треба ловити помилку відправки і писати її в лог.
2. `order_id` в сесію краще записувати до відправки листа, щоб користувач точно зміг
   відкрити сторінку свого замовлення.
3. Логіка створення замовлення вже винесена в `orders/services.py` з `transaction.atomic` - добре.
4. Відправку листа краще робити у фоні (Celery).

### Що застосував

- 1 і 2 - так. Тест `test_order_created_even_if_email_fails`.
- 3 - нічого не міняв.
- 4 - поки ні, Celery буде в ДЗ 31.

### Фінальний код

```python
            cart.clear()
            request.session["order_id"] = order.id
            try:
                send_order_created_email(order)
            except Exception:
                # замовлення вже створене, тому через пошту не показуємо помилку
                logger.exception("Could not send email for order %s", order.id)
            return redirect("orders:created", order_id=order.id)
```

---

## 3. `orders/views.py` - `stripe_webhook`

### Оригінальний код

```python
@csrf_exempt
@require_POST
def stripe_webhook(request):
    """Stripe сам повідомляє про оплату, навіть якщо користувач закрив вкладку."""
    payload = request.body
    signature = request.headers.get("Stripe-Signature", "")
    try:
        event = stripe.Webhook.construct_event(
            payload, signature, settings.STRIPE_WEBHOOK_SECRET
        )
    except (ValueError, stripe.error.SignatureVerificationError):
        return HttpResponse(status=400)

    if event["type"] == "checkout.session.completed":
        session = event["data"]["object"]
        order_id = session.get("metadata", {}).get("order_id")
        if order_id and session.get("payment_status") == "paid":
            Order.objects.filter(id=order_id).update(status=Order.Status.PAID)
            logger.info("Order %s paid (webhook)", order_id)

    return HttpResponse(status=200)
```

### Рекомендації AI

1. **Проблема:** `update(status=PAID)` міняє статус будь-якого замовлення. Stripe може
   надіслати той самий webhook повторно, і якщо замовлення вже `shipped`, воно знову
   стане `paid`. Оновлювати треба тільки замовлення зі статусом `new`.
2. Якщо `STRIPE_WEBHOOK_SECRET` не заданий, краще одразу відповідати 400 і писати
   помилку в лог, щоб було видно, що забули налаштувати.
3. Логувати запити з неправильним підписом.
4. `csrf_exempt` тут правильний, бо Stripe не може надіслати CSRF токен, а захищає підпис.

### Що застосував

- 1, 2, 3 - так. Тести `test_webhook_does_not_change_shipped_order`,
  `test_webhook_without_secret_is_rejected`.
- 4 - нічого не міняв.

### Фінальний код

```python
@csrf_exempt
@require_POST
def stripe_webhook(request):
    """Stripe сам повідомляє про оплату, навіть якщо користувач закрив вкладку.

    Підпис запиту перевіряється секретом STRIPE_WEBHOOK_SECRET.
    """
    if not settings.STRIPE_WEBHOOK_SECRET:
        logger.error("Stripe webhook called but STRIPE_WEBHOOK_SECRET is not set")
        return HttpResponse(status=400)

    payload = request.body
    signature = request.headers.get("Stripe-Signature", "")
    try:
        event = stripe.Webhook.construct_event(
            payload, signature, settings.STRIPE_WEBHOOK_SECRET
        )
    except (ValueError, stripe.error.SignatureVerificationError):
        logger.warning("Stripe webhook with bad signature")
        return HttpResponse(status=400)

    if event["type"] == "checkout.session.completed":
        session = event["data"]["object"]
        order_id = session.get("metadata", {}).get("order_id")
        if order_id and session.get("payment_status") == "paid":
            # оновлюємо тільки нові замовлення, щоб не зіпсувати статус "shipped"
            # і щоб повторний webhook нічого не міняв
            updated = Order.objects.filter(id=order_id, status=Order.Status.NEW).update(
                status=Order.Status.PAID
            )
            if updated:
                logger.info("Order %s paid (webhook)", order_id)

    return HttpResponse(status=200)
```
