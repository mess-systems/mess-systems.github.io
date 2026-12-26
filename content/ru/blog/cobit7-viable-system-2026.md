---
title: "COBIT 7 и модель жизнеспособной системы: что я нашёл в одной сноске"
date: 2026-12-26T16:18:00+03:00
weight: 36
draft: false
description: "Изучаю COBIT 7 и наткнулся в главе о принципах на сноску к докладу HICSS 2018, где систему IT governance реальной компании раскладывают по модели жизнеспособной системы Стаффорда Бира. Коротко о COBIT 7 и разбор статьи про Acerta."
---

Я изучаю свежий [COBIT 7](https://www.isaca.org/resources/cobit) от ISACA, который вышел [19 ноября 2026 года](https://www.isaca.org/about-us/newsroom/press-releases/2026/isaca-launches-updated-cobit-7-with-enhanced-assessment-model-and-modern-digital-platform). В главе про принципы системы управления есть сноска у шестого принципа: ссылка на доклад [Huygh и De Haes на HICSS-51 (2018)](https://scholarspace.manoa.hawaii.edu/bitstream/10125/50501/1/paper0614.pdf) о применении [модели жизнеспособной системы (VSM)](https://en.wikipedia.org/wiki/Viable_system_model) [Стаффорда Бира](https://en.wikipedia.org/wiki/Stafford_Beer) к IT governance.

Ниже сначала коротко о самом COBIT 7, потом разбор статьи с кейсом Acerta.

## Что такое COBIT 7

{{< glossary_tooltip text="COBIT" term_id="cobit" >}} 7 — это umbrella-фреймворк ISACA для {{< glossary_tooltip text="enterprise governance of information and technology (EGIT)" term_id="egit" >}}. Он дополняет {{< glossary_tooltip text="DTEF" term_id="dtef" >}} ([Digital Trust Ecosystem Framework](https://www.isaca.org/digital-trust)) и включает пять базовых публикаций: введение и методологию, каталог {{< glossary_tooltip text="целей governance и management" term_id="governance-and-management-objectives" >}}, *Design Guide*, *Implementation Guide* и новое руководство по оценке и управлению эффективностью {{< glossary_tooltip text="системы управления" term_id="governance-system" >}}.

В начале книги авторы оговаривают, чем COBIT не является: это не полное описание ИТ-среды, не фреймворк бизнес-процессов и не технический стандарт. Он не принимает решения за компанию — не выбирает стратегию, архитектуру или бюджет. Он задаёт набор компонентов, описывающих, какие решения нужно принимать, как и кто за них отвечает.

### Governance отдельно от management

Базовое разделение в COBIT проходит между {{< glossary_tooltip text="governance" term_id="governance" >}} и {{< glossary_tooltip text="management" term_id="management" >}}:

- **Governance** (домен **EDM**, 5 целей): совет директоров или управляющий орган оценивает потребности стейкхолдеров, задаёт направление через приоритеты и решения и отслеживает выполнение.
- **Management** (4 домена, 35 целей): исполнительное руководство планирует, строит, запускает и контролирует работу в рамках заданного направления. Домены: **APO** (14 целей — стратегия, архитектура, риски, безопасность, данные), **BAI** (11 — программы, требования, изменения, проекты), **DSS** (6 — эксплуатация, инциденты, непрерывность, контрольные процедуры) и **MEA** (4 — мониторинг, внутренний контроль, комплаенс, assurance).

Всего 40 целей. Их количество и названия не изменились относительно COBIT 2019, но детали внутри целей, активности процессов и ролевое описание организационных структур обновили.

Семь типов {{< glossary_tooltip text="компонентов системы управления" term_id="governance-system-components" >}}, из которых она строится:

1. процессы;
2. организационные структуры;
3. информация;
4. люди, навыки и компетенции;
5. принципы, политики и процедуры;
6. культура, этика и поведение;
7. сервисы, инфраструктура и приложения.

### Принципы

В главе 3 две группы {{< glossary_tooltip text="принципов COBIT" term_id="cobit-principles" >}}. Первая — шесть принципов системы управления:

1. создавать ценность для стейкхолдеров (баланс пользы, риска и ресурсов);
2. целостный подход (семь типов компонентов работают вместе);
3. динамичная система управления (*dynamic governance system*): при изменении любого фактора — стратегии, технологии, среды — нужно пересматривать влияние на систему; в книге прямо сказано, что динамический взгляд ведёт к *"viable and future-proof EGIT system"*;
4. *governance* отдельно от *management*;
5. адаптация под конкретную компанию через *design factors*;
6. сквозная система управления (*end-to-end governance system*): она должна охватывать компанию целиком — не только ИТ-департамент, а *"all technology and information processing the enterprise puts in place to achieve its goals, regardless of where the processing is located in the enterprise"*. На этом предложении стоит сноска на доклад Huygh и De Haes.

Вторая группа — три принципа самого фреймворка: опора на концептуальную модель (чтобы сохранять согласованность и допускать автоматизацию), открытость и гибкость (подключение новых *focus areas*), согласованность с основными стандартами.

### Design factors и goals cascade

Чтобы не внедрять все 40 целей с одинаковым приоритетом, COBIT использует {{< glossary_tooltip text="design factors" term_id="design-factors" >}} и {{< glossary_tooltip text="goals cascade" term_id="goals-cascade" >}} (драйверы стейкхолдеров → цели компании → цели выравнивания → цели *governance* и *management*).

В COBIT 7 теперь 13 *design factors* — в [пресс-релизе ISACA](https://www.isaca.org/about-us/newsroom/press-releases/2026/isaca-launches-updated-cobit-7-with-enhanced-assessment-model-and-modern-digital-platform) отмечены два новых: *Organizational Health Context* и *Information/Data Management Strategies*. Остальные: стратегия компании, цели компании, профиль ИТ-рисков (добавлены AI-сценарии), проблемы, связанные с ИТ, ландшафт угроз безопасности, требования комплаенса, роль I&T, модель сорсинга, методы реализации ИТ (с учётом AI и облака), стратегия принятия технологий и размер компании.

Существующие {{< glossary_tooltip text="focus areas" term_id="focus-areas" >}} из семейства COBIT 2019 (малый и средний бизнес, информационная безопасность, риски I&T, DevOps) остаются применимыми, так как каркас из 40 целей сохранён.

### Что улучшили в COBIT 7

В разделе 3.4 *«COBIT 7 Improvements»* названы четыре направления:

- **Гибкость и открытость** — *design factors* и открытая архитектура для добавления *focus areas*.
- **Актуальность** — привязка к современным стандартам, регуляторике, рискам AI и облачной разработке.
- **Предписывающее применение (*prescriptive application*)** — фреймворк описывается и как дескриптивный, и как прескриптивный: экземпляр модели, настроенный под компанию, выступает предписанием для построения её системы управления.
- **Управление эффективностью I&T** — модель оценки встроена в концептуальную модель и поддерживает три уровня: оценку на уровне совета директоров, верхнеуровневую оценку целей и детальную оценку возможностей компонентов.

Отдельно в [анонсе ISACA](https://www.isaca.org/about-us/newsroom/press-releases/2026/isaca-launches-updated-cobit-7-with-enhanced-assessment-model-and-modern-digital-platform) перечислено, что рабочий процесс в *Design Guide* упростили с четырёх шагов до трёх, организационные структуры переписали через роли вместо задач, а в скоринге *design factors* разделили текущую ситуацию и взгляд вперёд.

## Та самая сноска: Huygh и De Haes (HICSS-51, 2018)

Сноска ведёт на доклад *«Using the Viable System Model to Study IT Governance Dynamics: Evidence from a Single Case Study»* (Тим Хёйг и Стивен Де Хаес, Антверпенский университет; [PDF](https://scholarspace.manoa.hawaii.edu/bitstream/10125/50501/1/paper0614.pdf), [карточка в ScholarSpace](https://hdl.handle.net/10125/50501)). В разделе благодарностей COBIT 7 Стивен Де Хаес указан среди *Expert Reviewers* книги.

Авторы используют {{< glossary_tooltip text="управленческую кибернетику" term_id="management-cybernetics" >}} и {{< glossary_tooltip text="модель жизнеспособной системы (VSM)" term_id="viable-system-model" >}} Стаффорда Бира, а также {{< glossary_tooltip text="теорему о хорошем регуляторе" term_id="good-regulator-theorem" >}} Конанта — Эшби ([подробнее](https://en.wikipedia.org/wiki/Good_regulator)): чтобы управлять сложной системой, нужна её модель, содержащая все существенные аспекты. Разбор опирается на четыре понятия VSM:

- **{{< glossary_tooltip text="viability (жизнеспособность)" term_id="viability" >}}** — способность продолжать выполнять свою цель на фоне изменений и сложности среды;
- **{{< glossary_tooltip text="requisite variety" term_id="requisite-variety" >}}** ([необходимое разнообразие](https://en.wikipedia.org/wiki/Variety_(cybernetics))) — закон Эшби: разнообразие управляющего элемента должно быть не меньше разнообразия управляемого;
- **{{< glossary_tooltip text="recursion (рекурсия)" term_id="recursion" >}}** — любая жизнеспособная система содержит вложенные жизнеспособные системы и сама входит в более крупную;
- **{{< glossary_tooltip text="transduction (трансдукция)" term_id="transduction" >}}** — перевод сообщений между частями системы на понятный получателю язык с сохранением нужного разнообразия.

### Кейс Acerta

Авторы проверили VSM на бельгийском HR-провайдере **Acerta** (зарплата, социальное страхование, пособия и административные процессы). В компании было больше 1300 сотрудников в 38 офисах, оборот за 2015 год — чуть больше 160 млн евро, ИТ-бюджет — 49 млн евро (около 70% на *run the business* и 30% на *change the business*; порядка 30% всех расходов компании).

Интервью провели с четырьмя ролями: CIO (четыре встречи), менеджер по IT governance, управляющий директор направления расчёта зарплаты (самый большой бюджет на ИТ-проекты) и корпоративный архитектор внутренних сервисных доменов.

Практики Acerta разложились на пять подсистем VSM, канал аудита и каналы связи сразу на **двух уровнях рекурсии**: корпоративном (`recursion 0`) и уровне бизнес-доменов (`recursion -1`).

| Элемент VSM | Корпоративный уровень (`recursion 0`) | Уровень бизнес-домена (`recursion -1`) |
| --- | --- | --- |
| **{{< glossary_tooltip text="S1" term_id="vsm-system-1" >}}** (операции) | Activity Steering Committee (ASC) в каждом бизнес-домене, отвечающие за ИТ-активы домена | Project Steering Committees (PSC) и Maintenance Steering Committees (MSC) |
| **{{< glossary_tooltip text="S2" term_id="vsm-system-2" >}}** (координация) | Enterprise Architecture Forum (EAF): согласует ИТ-активы между доменами и поддерживает управление изменениями | Release management: координирует переход из *change* в *run* |
| **{{< glossary_tooltip text="S3" term_id="vsm-system-3" >}}** (управление и целостность) | Жёсткие юридические и корпоративные требования (например, ИБ-требования через комитет по рискам) | ASC: распределяет ИТ-бюджет домена между инвестициями, проектами, сопровождением и *break & fix* |
| **{{< glossary_tooltip text="S3*" term_id="vsm-system-3-star" >}}** (независимый аудит в обход локального руководства) | Внешний ИТ-аудит и учебные симуляции ИТ-кризисов | — |
| **{{< glossary_tooltip text="S4" term_id="vsm-system-4" >}}** (разведка среды) | EAF отслеживает новые технологии и варианты их применения в Acerta | Совет домена под руководством архитектора домена: обсуждает возможности новых приложений |
| **{{< glossary_tooltip text="S5" term_id="vsm-system-5" >}}** (идентичность и политика) | Надзор совета директоров: годовая стратегия от CIO, ИТ-метрики в ежемесячных отчётах (*transduction*), отдельный комитет под крупный стратегический проект (*new wages engine*) | Управляющий директор домена: переводит стратегию и ценности Acerta на уровень домена |
| **{{< glossary_tooltip text="Гомеостат S3–S4" term_id="s3-s4-homeostat" >}}** (баланс настоящего и будущего) | Стратегическое планирование и долгосрочный ИТ-бюджет между EAF и правлением под надзором совета директоров | Управление портфелем и приоритизация проектов у управляющего директора домена |

Отдельно в статье описан **{{< glossary_tooltip text="алгедонический канал" term_id="algedonic-channel" >}}** — короткий путь для тревожных сигналов сразу наверх, мимо обычных фильтров. В Acerta он работает двумя способами: проектный комитет (PSC) эскалирует проблему до правления и совета директоров, если проект сбивается с курса; а при инциденте уровня *very high* в эксплуатации система управления инцидентами автоматически отправляет письмо всему правлению.

### Динамика, а не застывшая схема

Главный акцент статьи — динамика: как система меняет собственное разнообразие в ответ на сложность среды:

- Когда стартовал крупный проект *new wages engine*, совет директоров создал под него отдельный комитет мониторинга. CIO сказал авторам, что с вероятностью 99% этот комитет не сохранится после завершения проекта, но его снова соберут под следующую задачу такого же масштаба.
- Частота встреч меняется вслед за нагрузкой: EAF перешёл с режима раз в две недели на еженедельный в период крупных изменений; советы доменов собираются чаще, когда в работе много сложных проектов.
- Состав встреч подстраивается под повестку: на совет домена зовут узких технических архитекторов под конкретную тему.
- Объём бизнес-кейса зависит от типа и размера инвестиции — для обязательных регуляторных проектов его готовят менее подробно.

Вывод авторов: практика Acerta хорошо ложится на структуру и логику VSM, поэтому VSM можно использовать как *blueprint* — прескриптивное описание того, какие функции обязаны быть в любой системе IT governance, как они связаны и какая динамика в них возникает. Ровно это слово — *prescriptive* — стоит и в разделе 3.4 COBIT 7.

Ограничения авторы называют прямо. Это один описательный кейс компании, которую выбрали специально за высокую зависимость от ИТ и недавние вложения в governance. В качестве базового фреймворка в статье цитируется ещё COBIT 5 (2012 года). Для обобщения нужны лонгитюдные исследования (например, *action research*), выборка крайних случаев и *design science* под конкретные контексты вроде МСБ или межорганизационных связей.

## Почему эта сноска мне важна

Тема жизнеспособных систем мне очень интересна. Книги Бира я перечитываю и нахожу в них параллели с сегодняшними изменениями в компаниях. Модель жизнеспособной системы стала одной из причин, почему появился этот блог: от неё я пришёл к работам [Рассела Акоффа](https://en.wikipedia.org/wiki/Russell_L._Ackoff), и из этого вырос mess.systems.

## Ссылки

- [ISACA — COBIT](https://www.isaca.org/resources/cobit)
- [ISACA — пресс-релиз о запуске COBIT 7 (19 ноября 2026)](https://www.isaca.org/about-us/newsroom/press-releases/2026/isaca-launches-updated-cobit-7-with-enhanced-assessment-model-and-modern-digital-platform)
- [ISACA — Digital Trust Ecosystem Framework (DTEF)](https://www.isaca.org/digital-trust)
- [Huygh, T., De Haes, S. — Using the Viable System Model to Study IT Governance Dynamics (HICSS-51, 2018, PDF)](https://scholarspace.manoa.hawaii.edu/bitstream/10125/50501/1/paper0614.pdf)
- [Huygh, T., De Haes, S. — карточка доклада в ScholarSpace (hdl:10125/50501)](https://hdl.handle.net/10125/50501)
- [Viable system model (Wikipedia)](https://en.wikipedia.org/wiki/Viable_system_model)
- [Stafford Beer (Wikipedia)](https://en.wikipedia.org/wiki/Stafford_Beer)
- [Russell L. Ackoff (Wikipedia)](https://en.wikipedia.org/wiki/Russell_L._Ackoff)
- [Good regulator theorem — Conant & Ashby (Wikipedia)](https://en.wikipedia.org/wiki/Good_regulator)
- [Variety in cybernetics (Wikipedia)](https://en.wikipedia.org/wiki/Variety_(cybernetics))
- [Словарь терминов mess.systems](/ru/glossary/)
