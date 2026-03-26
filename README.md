# Beautiful QR Studio

Python-приложение для генерации красивых QR-кодов с 10 готовыми дизайнерскими вариантами и полным кастомным режимом.

## Возможности

- 10 пресетов дизайна: `Mono Noir`, `Sunset Bloom`, `Aurora Mint`, `Ocean Glass`, `Candy Pop`, `Forest Gold`, `Neon Pulse`, `Terracotta`, `Lavender Dream`, `Midnight Copper`
- режим `Custom` для ручной настройки
- формы модулей: `square`, `rounded`, `circle`, `diamond`
- формы глаз: `square`, `rounded`, `circle`
- однотонная заливка или градиент
- декоративный фон: `none`, `dots`, `grid`, `diagonal`, `waves`
- экспорт PNG в высоком разрешении
- desktop UI на `tkinter`

## Установка

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Запуск

```powershell
python app.py
```

## Как пользоваться

1. Вставьте ссылку, текст или любой контент в левое поле.
2. Выберите один из 10 дизайнов или переключитесь на `Custom`.
3. При необходимости настройте форму, цвета, градиент, фон, отступы и размер модулей.
4. Нажмите `Обновить превью`.
5. Нажмите `Сохранить PNG`, чтобы экспортировать итоговый QR-код.

## Структура

- `app.py` - интерфейс приложения
- `presets.py` - 10 готовых стилей и значения по умолчанию для кастомного режима
- `qr_renderer.py` - генерация матрицы QR и художественный рендер в изображение
