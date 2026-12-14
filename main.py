import json
import os
from pathlib import Path

import requests
import yadisk


SAJT_KOTOV = "https://cataas.com"
NAZVANIE_GRUPPY = "PD-164"  # поменять на свою
IMYA_OTCHETA = "backup_report.json"
LOKALNYJ_FAJL = "kot.jpg"


def poluchit_kartinku(tekst):
    adres = f"{SAJT_KOTOV}/cat/cute/says/{requests.utils.quote(tekst)}"
    print(f"Качаю картинку: {adres}")

    otvet = requests.get(adres, timeout=(10, 60))
    otvet.raise_for_status()

    tip = otvet.headers.get("Content-Type", "")
    if "image" not in tip:
        raise ValueError(f"Пришло не изображение, а {tip}")

    print(f"Получил {len(otvet.content)} байт")
    return otvet.content


def zalit_na_disk(token, put_k_fajlu, imya_na_diske, papka_gruppy):
    klient = yadisk.Client(token=token)

    with klient:
        if not klient.check_token():
            raise RuntimeError("Токен не работает")

        put_k_papke = f"/{papka_gruppy}"
        if not klient.exists(put_k_papke):
            print(f"Создаю папку {put_k_papke}")
            klient.mkdir(put_k_papke)
        else:
            print(f"Папка {put_k_papke} уже есть")

        put_na_diske = f"{put_k_papke}/{imya_na_diske}"

        print(f"Заливаю на диск: {put_na_diske}")
        klient.upload(str(put_k_fajlu), put_na_diske, overwrite=True)

        info = klient.get_meta(put_na_diske)

        return {
            "put_na_diske": put_na_diske,
            "razmer": info.size,
            "sozdan": info.created.isoformat() if info.created else None,
            "izmenen": info.modified.isoformat() if info.modified else None,
            "md5": info.md5,
            }


def sobrat_otchet(tekst, razmer_lokalnyj, info_s_diska, papka_gruppy):
    return {
        "gruppa": papka_gruppy,
        "istochnik": {
            "api": "cataas.com",
            "tekst": tekst,
        },
        "fajl": {
            "imya": f"{tekst}.jpg",
            "razmer_lokalnyj_bajt": razmer_lokalnyj,
            "razmer_na_diske_bajt": info_s_diska["razmer"],
            "put_na_diske": info_s_diska["put_na_diske"],
            "md5": info_s_diska["md5"],
        },
        "yandeks_disk": {
            "sozdan": info_s_diska["sozdan"],
            "izmenen": info_s_diska["izmenen"],
        },
    }


def main():
    print("Резервное копирование котиков на Яндекс.Диск")

    tekst = input("Введите текст для картинки: ").strip()
    if not tekst:
        print("Текст пустой, не пойдёт")
        return 1

    token = os.environ.get("YANDEX_DISK_TOKEN")
    if not token:
        token = input("Введите токен Яндекс.Диска: ").strip()
    if not token:
        print("Токен пустой, не пойдёт")
        return 1

    try:
        kartinka = poluchit_kartinku(tekst)
    except Exception as oshibka:
        print(f"Не смог получить картинку: {oshibka}")
        return 1

    put_lokalno = Path(LOKALNYJ_FAJL)
    put_lokalno.write_bytes(kartinka)
    print(f"Сохранил локально: {put_lokalno} ({put_lokalno.stat().st_size} байт)")

    try:
        info_s_diska = zalit_na_disk(
            token=token,
            put_k_fajlu=put_lokalno,
            imya_na_diske=f"{tekst}.jpg",
            papka_gruppy=NAZVANIE_GRUPPY,
        )
    except Exception as oshibka:
        print(f"Не смог залить на диск: {oshibka}")
        return 1

    print(f"Залил: {info_s_diska['put_na_diske']}")
    print(f"Размер на диске: {info_s_diska['razmer']} байт")

    otchet = sobrat_otchet(
        tekst=tekst,
        razmer_lokalnyj=len(kartinka),
        info_s_diska=info_s_diska,
        papka_gruppy=NAZVANIE_GRUPPY,
    )

    put_k_otchetu = Path(IMYA_OTCHETA)
    put_k_otchetu.write_text(
        json.dumps(otchet, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"Отчёт сохранён: {put_k_otchetu}")

    print(json.dumps(otchet, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())