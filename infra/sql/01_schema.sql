-- Учебная схема данных процесса «Предоставление объекта недвижимости в аренду и сопровождение арендатора».
-- Реализует логическую модель подраздела 2.2 отчета: объекты, помещения, договоры, заявки и план работ.

CREATE TABLE property (
    id     serial PRIMARY KEY,
    code   text NOT NULL UNIQUE,
    name   text NOT NULL,
    kind   text NOT NULL CHECK (kind IN ('офисный', 'складской', 'торговый')),
    floors integer NOT NULL CHECK (floors > 0)
);

CREATE TABLE unit (
    id          serial PRIMARY KEY,
    property_id integer NOT NULL REFERENCES property (id),
    code        text NOT NULL UNIQUE,
    floor       integer NOT NULL,
    kind        text NOT NULL CHECK (kind IN ('офис', 'склад', 'общее')),
    area_m2     numeric(8, 1) NOT NULL CHECK (area_m2 > 0)
);

-- Арендатор хранится под обезличенным кодом; реквизиты и контакты ведутся в договорной системе.
CREATE TABLE tenant (
    id             serial PRIMARY KEY,
    code           text NOT NULL UNIQUE,
    legal_form     text NOT NULL CHECK (legal_form IN ('ООО', 'АО', 'ИП')),
    notify_channel text NOT NULL CHECK (notify_channel IN ('почта', 'мессенджер', 'портал'))
);

CREATE TABLE lease (
    id           serial PRIMARY KEY,
    tenant_id    integer NOT NULL REFERENCES tenant (id),
    unit_id      integer NOT NULL REFERENCES unit (id),
    starts_on    date NOT NULL,
    ends_on      date NOT NULL CHECK (ends_on > starts_on),
    sla_class    char(1) NOT NULL CHECK (sla_class IN ('A', 'B', 'C')),
    repair_terms text NOT NULL CHECK (repair_terms IN ('стандарт', 'полный сервис')),
    access_from  time NOT NULL,
    access_to    time NOT NULL CHECK (access_to > access_from)
);

CREATE TABLE category (
    code      text PRIMARY KEY,
    name      text NOT NULL,
    kind      text NOT NULL CHECK (kind IN ('авария', 'инженерные системы', 'помещение', 'отделка')),
    skill     text NOT NULL,
    part      text NOT NULL CHECK (part IN ('здание', 'помещение')),
    est_hours numeric(4, 1) NOT NULL CHECK (est_hours > 0)
);

CREATE TABLE sla_rule (
    sla_class  char(1) NOT NULL CHECK (sla_class IN ('A', 'B', 'C')),
    priority   char(2) NOT NULL CHECK (priority IN ('P1', 'P2', 'P3', 'P4')),
    reaction_h numeric(5, 1) NOT NULL CHECK (reaction_h > 0),
    resolve_h  numeric(5, 1) NOT NULL CHECK (resolve_h >= reaction_h),
    PRIMARY KEY (sla_class, priority)
);

CREATE TABLE technician (
    id          serial PRIMARY KEY,
    code        text NOT NULL UNIQUE,
    property_id integer REFERENCES property (id),  -- NULL: мобильный техник
    day_start   time NOT NULL,
    day_end     time NOT NULL CHECK (day_end > day_start)
);

CREATE TABLE technician_skill (
    technician_id integer NOT NULL REFERENCES technician (id),
    skill         text NOT NULL,
    PRIMARY KEY (technician_id, skill)
);

CREATE TABLE service_request (
    id             serial PRIMARY KEY,
    created_at     timestamp NOT NULL,
    unit_id        integer NOT NULL REFERENCES unit (id),
    category       text NOT NULL REFERENCES category (code),
    scale          text NOT NULL CHECK (scale IN ('помещение', 'этаж', 'объект')),
    channel        text NOT NULL CHECK (channel IN ('портал', 'телефон', 'почта', 'мессенджер', 'обход', 'система')),
    status         text NOT NULL DEFAULT 'открыта' CHECK (status IN ('открыта', 'назначена', 'выполнена')),
    tenant_fault   boolean NOT NULL DEFAULT false,
    tenant_consent boolean NOT NULL DEFAULT false,
    closed_at      timestamp CHECK (closed_at IS NULL OR closed_at >= created_at),
    -- решение системы при регистрации: хранится вместе с заявкой, чтобы его можно было проверить и оспорить
    priority       char(2) CHECK (priority IN ('P1', 'P2', 'P3', 'P4')),
    responsible    text CHECK (responsible IN ('собственник', 'арендатор')),
    resolve_due    timestamp
);
CREATE INDEX service_request_open_idx ON service_request (unit_id, category) WHERE status <> 'выполнена';

-- Утвержденный диспетчером план работ.
CREATE TABLE assignment (
    id            serial PRIMARY KEY,
    request_id    integer NOT NULL UNIQUE REFERENCES service_request (id),
    technician_id integer NOT NULL REFERENCES technician (id),
    starts_at     timestamp NOT NULL,
    ends_at       timestamp NOT NULL CHECK (ends_at > starts_at),
    approved_at   timestamp NOT NULL
);
