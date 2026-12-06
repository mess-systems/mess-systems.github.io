---
title: "Minisign 2: постквантовые подписи SLH-DSA для файлов"
date: 2026-12-06T18:00:00+03:00
weight: 22
description: "Техническая заметка: Minisign 2 добавляет постквантовые подписи SLH-DSA (FIPS 205). Три команды, чтобы попробовать, реальный вывод, версии реализаций и где я собираюсь это применить."
---

**Лид:** Minisign подписывает файлы и проверяет подписи. Алгоритмы и параметры в нём не выбираются, публичные ключи короткие, основных команд всего три. Вторая версия добавляет постквантовые подписи SLH-DSA (FIPS 205, раньше SPHINCS+) и сохраняет прежний формат. Ниже: что изменилось, как попробовать и где я собираюсь это применить.

Дата: 6 декабря 2026. Версии сверены с репозиториями 6 декабря 2026.

## Вторая версия меняет алгоритм подписи и сохраняет формат

Minisign появился в 2015 году как замена PGP для подписи файлов: маленькая спецификация, простой интерфейс, короткие ключи, которые удобно копировать. Первая версия подписывает алгоритмом Ed25519. Вторая добавляет SLH-DSA, консервативную хешевую схему, которую NIST стандартизовал в FIPS 205. Используется набор параметров SLH-DSA-SHA2-128s. Публичный ключ на уровне 128 бит занимает те же 32 байта, что и ключ Ed25519. Сама подпись SLH-DSA занимает 7856 байт, и в моём прогоне файл подписи с комментариями получился 10,6 КБ.

Достаточно большой квантовый компьютер, если его построят, сломает Ed25519. Против SLH-DSA известного квантового алгоритма нет.

За скорость тоже платим. У меня подпись файла занимает около 0,44 с, проверка около 1 мс (AMD Ryzen 9 9950X). С паролем на ключе выходит около 1,5 с, остальное время уходит на расшифровку ключа. Автор пишет, что для подписи обновлений эта разница незаметна.

Автор рассматривал FAEST: маленькие ключи и подписи, только симметричные примитивы. Отказался, потому что NIST его ещё не стандартизовал, а формату подписи нужна стабильность на годы.

Формат ключей и подписей тот же, меняется только метка: `minisign2`. Рекомендуемые имена файлов: `minisign2.key`, `minisign2.pub` и `<файл>.minisig2`. Ключи и подписи Ed25519 продолжают работать, флаг `-E` создаёт такую пару или выбирает её. Старые версии minisign 0.12 и раньше подписи SLH-DSA не проверяют. Подписи SLH-DSA рандомизированы: две подписи одного файла отличаются.

В подписи есть доверенный комментарий (trusted comment): строка метаданных, которую нельзя изменить без секретного ключа. Туда кладут версию, дату или имя файла, и это защищает от отката на старую версию: по подписи видно, что файл старше того, который ждут. В подписи SLH-DSA доверенный комментарий покрыт самой подписью, отдельной строки для него нет.

Для контейнеров и OCI-образов есть отдельный инструмент cosign (проект Sigstore): он подписывает образы, а подписи хранит в реестре рядом с образом. Minisign я оставляю для обычных файлов.

## Ключ, подпись и проверка делаются тремя командами

На 6 декабря 2026 minisign2 поддерживают три реализации: minisign 2.0.0 (вышел 5 декабря), Minizign 0.2.1 (Zig, 0.2.0 вышел 4 декабря, 0.2.1 5 декабря) и go-minisign v0.3.0 (библиотека Go, 5 декабря). Дальше команды minisign 2.0.0, вывод реальный.

По умолчанию `minisign -G` кладёт секретный ключ в `~/.minisign/minisign2.key`, а публичный в `minisign2.pub` в текущей папке. Я задал оба пути флагами `-s` и `-p`. Ключ одноразовый, из временной папки.

```console
$ minisign -G -s minisign2.key -p minisign2.pub
Please enter a password to protect minisign2.key.

Password:
Password (one more time):
Deriving a key from the password in order to encrypt the secret key... done

The secret key was saved as minisign2.key - Keep it secret!
The public key was saved as minisign2.pub - That one can be public.

Files signed using this key pair can be verified with the following command:

minisign -Vm <file> -P U0zeHACORGiXO2JkIe0ucVY32HW7HWUpAmGImHBh7yEtuVmgc4Ct2tJ9

minisign 0.12 and earlier can't verify signatures made with this key pair.
```

Подпись файла с доверенным комментарием:

```console
$ minisign -S -s minisign2.key -m file.txt -t "test file, minisign 2.0.0"
Password (minisign2.key):
Deriving a key from the password and decrypting the secret key... done
```

Появляется файл `file.txt.minisig2`. Проверка:

```console
$ minisign -Vm file.txt -p minisign2.pub
Signature and comment signature verified
Trusted comment: test file, minisign 2.0.0
```

Если в файле поменять хотя бы байт, проверка падает с `Signature verification failed` и кодом возврата 1. Файл подписи состоит из трёх строк: недоверенный комментарий, сама подпись в base64 и доверенный комментарий. Для скриптов пригодятся `-Q` (печатает только доверенный комментарий) и `-P` (публичный ключ строкой). По умолчанию в доверенный комментарий попадают метка времени и имя файла.

У Minizign те же короткие флаги: `minizign -G -s minisign2.key -p minisign2.pub`, `minizign -S -s minisign2.key -m file.txt`, `minizign -V -p minisign2.pub -m file.txt`. Автор называет Minizign референсной реализацией, новые возможности появляются в ней первыми. go-minisign работает только как библиотека.

## Где я собираюсь это применить

1. Подпись git bundle, который кодирующий агент передаёт на ревью. В доверенный комментарий кладу имя ветки и id коммита, ревью проверяет подпись и совпадение с ожидаемыми. Так ветку не подменят по пути.
2. Подпись релизных артефактов публичных проектов mess.systems. Публичный ключ лежит в репозитории и в README, рядом команда проверки.

## Источники

- Frank Denis. Minisign 2 is here, 4 декабря 2026: https://00f.net/2026/12/04/minisign2/
- minisign 2.0.0: https://github.com/jedisct1/minisign/releases/tag/2.0.0
- Minizign 0.2.0 и 0.2.1: https://github.com/jedisct1/zig-minisign/releases
- go-minisign v0.3.0: https://github.com/jedisct1/go-minisign/releases/tag/v0.3.0
- Документация minisign, формат подписи SLH-DSA: https://jedisct1.github.io/minisign/
- FIPS 205, Stateless Hash-Based Digital Signature Standard: https://csrc.nist.gov/pubs/fips/205/final
- cosign, подпись контейнерных образов: https://docs.sigstore.dev/cosign/signing/signing_with_containers/
