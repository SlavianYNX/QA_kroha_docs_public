"""Probe: проверка поведения сервера при смене email на дубликат.

Фактовая проверка: сервер ОТКЛОНЯЕТ или ПРИНИМАЕТ дубликат email при смене в настройках.
"""
from __future__ import annotations

import sys
import io
import json
import uuid

import pytest

from market import settings
from market.cases import case
from market.pages.register import RegisterPage

# Fix encoding for Windows console
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')


@case("PROBE-EMAIL-DUP")
@pytest.mark.p0
def test_probe_change_email_duplicate(login, page):
    """Фактическая проверка: можно ли сменить email на уже используемый.
    
    Результат фактической проверки поведения сервера.
    """
    # --- 1. Создаём аккаунт А ---
    email_a = f"probe-a-{uuid.uuid4().hex[:6]}@kroha.test"
    email_b = f"probe-b-{uuid.uuid4().hex[:6]}@kroha.test"
    
    print(f"\n[INFO] Email аккаунта А: {email_a}")
    print(f"[INFO] Email аккаунта Б: {email_b}")
    
    # Регистрируем аккаунт А
    reg = RegisterPage(page).open()
    reg.fill(
        name="Тест Аккаунт А",
        email=email_a,
        city="Москва",
        password="Abcdef12",
        agree=True,
    )
    reg.submit()
    page.locator("body").wait_for(state="attached")  # ждём загрузки страницы
    print(f"[INFO] Аккаунт А создан. URL: {page.url}")
    
    # Выход
    page.context.clear_cookies()
    page.locator("body").wait_for(state="attached")  # ждём перезагрузки
    
    # --- 2. Создаём аккаунт Б ---
    reg = RegisterPage(page).open()
    reg.fill(
        name="Тест Аккаунт Б",
        email=email_b,
        city="Москва",
        password="Abcdef12",
        agree=True,
    )
    reg.submit()
    page.locator("body").wait_for(state="attached")  # ждём загрузки страницы
    print(f"[INFO] Аккаунт Б создан. URL: {page.url}")
    
    # --- 3. Входим как Б ---
    from market.pages.auth import AuthPage
    auth = AuthPage(page)
    logged_in = auth.login(email_b, "Abcdef12")
    print(f"[INFO] Вход под Б: {logged_in}. URL: {page.url}")
    
    # --- 4. Открываем настройки ---
    from market.pages.account import AccountPage
    acc = AccountPage(page).open("settings")
    print(f"[INFO] Настройки открыты. URL: {page.url}")
    
    # --- 5. Ищем DOM-структуру email-секции ---
    print(f"\n[INFO] Анализируем DOM email-секции...")
    
    email_section_dom = page.evaluate("""
        (() => {
            const sections = document.querySelectorAll('[class*="email"], [id*="email"], section, div');
            const results = [];
            
            for (const section of sections) {
                if (section.innerText && section.innerText.includes('Текущий email:')) {
                    results.push({
                        tag: section.tagName,
                        id: section.id,
                        className: section.className,
                        innerHTML: section.innerHTML.substring(0, 1000),
                        children: Array.from(section.children || []).map(c => ({
                            tag: c.tagName,
                            text: (c.innerText || '').substring(0, 100),
                            className: c.className
                        }))
                    });
                }
            }
            
            return results;
        })()
    """)
    
    print(f"[INFO] Найдено секций email: {len(email_section_dom)}")
    for i, section in enumerate(email_section_dom):
        print(f"\n  Секция [{i}]:")
        print(f"    tag: {section['tag']}")
        print(f"    id: {section['id']}")
        print(f"    class: {section['className']}")
        print(f"    HTML (первые 500 символов):")
        print(f"    {section['innerHTML'][:500]}")
        
        if section.get('children'):
            print(f"    Children:")
            for child in section['children'][:10]:
                print(f"      - {child['tag']}: '{child['text']}' class={child['className']}")
    
    # --- 6. Раскрываем details (accordion) "Изменить email" ---
    print(f"\n[INFO] Раскрываем details.email-change-details...")
    
    # details уже может быть открыт или закрыт
    details_status = page.evaluate("""
        (() => {
            const details = document.querySelector('details.email-change-details');
            if (!details) return {found: false};
            const summary = details.querySelector('summary');
            
            return {
                found: true,
                was_open: details.open,
                has_summary: !!summary,
                summary_text: summary ? summary.textContent.trim() : null,
                innerHTML: details.innerHTML.substring(0, 500)
            };
        })()
    """)
    
    print(f"[INFO] details.status: {details_status}")
    
    # Пробуем кликнуть по summary
    if details_status.get('found') and not details_status.get('was_open'):
        summary_clicked = page.evaluate("""
            (() => {
                const details = document.querySelector('details.email-change-details');
                if (!details) return {clicked: false};
                
                const summary = details.querySelector('summary');
                if (summary) {
                    summary.click();
                    return {clicked: true, via: 'summary'};
                } else {
                    details.click();
                    return {clicked: true, via: 'details'};
                }
            })()
        """)
        
        print(f"[INFO] summary клик: {summary_clicked}")
        
        # Ждём раскрытия details
        page.locator("details.email-change-details").wait_for(
            state="attached", timeout=5000
        )
        
        # Проверяем что раскрылось
        now_open = page.evaluate("""
            (() => {
                const details = document.querySelector('details.email-change-details');
                return details ? details.open : false;
            })()
        """)
        print(f"[INFO] details.open после клика: {now_open}")
    
    # --- 7. Ищем форму email_request после раскрытия ---
    print(f"\n[INFO] Ищем форму email_request...")
    
    form_info = page.evaluate("""
        (() => {
            // Ищем по action и по class
            const form = document.querySelector('form.email-change-form') || document.querySelector('form[action*="email_request"]');
            if (!form) return {found: false};
            
            return {
                found: true,
                action: form.getAttribute('action'),
                method: form.getAttribute('method'),
                className: form.className,
                inputs: Array.from(form.querySelectorAll('input')).map(inp => ({
                    name: inp.name,
                    id: inp.id,
                    type: inp.type,
                    value: inp.value ? '(has value)' : '',
                    visible: inp.offsetParent !== null
                })),
                buttons: Array.from(form.querySelectorAll('button, input[type="submit"]')).map(btn => ({
                    type: btn.type || btn.getAttribute('type'),
                    text: (btn.innerText || '').trim().substring(0, 50)
                })),
                fullHTML: form.innerHTML.substring(0, 2000)
            };
        })()
    """)
    
    print(f"[INFO] Форма найдена: {form_info.get('found')}")
    if form_info.get('found'):
        print(f"  action: {form_info.get('action')}")
        print(f"  method: {form_info.get('method')}")
        print(f"  class: {form_info.get('className')}")
        inputs = form_info.get('inputs')
        if isinstance(inputs, str):
            print(f"  inputs: {inputs}")
        else:
            print(f"  inputs: {json.dumps(inputs, indent=2) if inputs else 'N/A'}")
        print(f"  buttons: {form_info.get('buttons')}")
        full_html = form_info.get('fullHTML', 'N/A')
        if isinstance(full_html, str):
            print(f"\n  Полная HTML формы:\n  {full_html[:1500]}")
        else:
            print(f"\n  Полная HTML формы: {full_html}")
    
    # --- 8. Заполняем и отправляем форму ---
    if form_info.get('found'):
        print(f"\n[INFO] Заполняем форму email_request...")
        
        # Используем form.email-change-form (найдена ранее)
        result = page.evaluate(f"""
            (() => {{
                // Ищем форму по class (она внутри раскрытого details)
                const form = document.querySelector('form.email-change-form');
                if (!form) return {{error: 'form not found', details: document.querySelector('details.email-change-details')?.open}};
                
                const emailNew = form.querySelector('#email-new');
                const emailPass = form.querySelector('#email-password');
                const submitBtn = form.querySelector('button[type="submit"]');
                
                if (!emailNew || !emailPass) return {{error: 'inputs not found', has_email_new: !!emailNew, has_email_pass: !!emailPass}};
                
                emailNew.value = '{email_a}';
                emailPass.value = 'Abcdef12';
                
                // Trigger events
                ['input', 'change'].forEach(evt => {{
                    emailNew.dispatchEvent(new Event(evt, {{bubbles: true}}));
                    emailPass.dispatchEvent(new Event(evt, {{bubbles: true}}));
                }});
                
                if (submitBtn) {{
                    submitBtn.click();
                    return {{submitted: true, via: 'button'}};
                }} else {{
                    form.submit();
                    return {{submitted: true, via: 'form'}};
                }}
            }})()
        """)
        
        print(f"[INFO] Результат отправки: {result}")
        
        # Ждём результат (перенаправление или alert)
        try:
            page.locator(".alert, [role=\"alert\"], .field-error").wait_for(
                state="attached", timeout=10000
            )
        except Exception:
            # Может быть перенаправление или alert без элемента
            page.locator("body").wait_for(state="attached", timeout=5000)
    
    # --- 9. Смотрим фактический результат ---
    print(f"\n[INFO] === ФАКТИЧЕСКИЙ РЕЗУЛЬТАТ ===")
    
    page_text = page.locator("body").inner_text()
    
    # Ищем alert-элементы
    errors = page.evaluate("""
        Array.from(document.querySelectorAll('.alert, [role="alert"], .field-error, [class*="error"], [class*="success"], [class*="ok"], .flash'))
            .filter(el => el.offsetParent !== null && el.innerText.trim())
            .map(el => el.innerText.trim().substring(0, 300));
    """)
    
    print(f"\n[INFO] Alert-элементы ({len(errors)}):")
    for err in errors:
        print(f"  - {err}")
    
    # Проверяем текущий email
    current_email_match = page_text.find('Текущий email:')
    if current_email_match >= 0:
        current_email = page_text[current_email_match:current_email_match+100].split('\n')[0].replace('Текущий email:', '').strip()
        print(f"\n[INFO] Текущий email: {current_email}")
        
        if email_a in current_email:
            print(f"\n🐛 [BUG] EMAIL ИЗМЕНЁН НА ДУБЛИКАТ!")
            print(f"   Аккаунт Б теперь имеет email {email_a}")
            print(f"   Это КРИТИЧЕСКИЙ БАГ!")
        else:
            print(f"\n✅ [OK] Email не изменён")
            if any('уже' in e.lower() or 'занят' in e.lower() or 'существует' in e.lower() for e in errors):
                print(f"   Сервер корректно отклонил дубликат email.")
    else:
        print(f"\n[INFO] Блок 'Текущий email' не найден в тексте")
    
    print(f"\n[INFO] ФИНАЛЬНЫЙ URL: {page.url}")
    
    # Скриншот
    try:
        page.screenshot(path=r"D:\ПРОЕКТЫ_АКАТОСФЕРА\Кроха\artifacts\probe_email_duplicate.png", full_page=True)
        print(f"[INFO] Скриншот сохранён")
    except Exception:
        pass
