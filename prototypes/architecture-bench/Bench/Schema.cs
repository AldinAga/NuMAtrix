namespace Bench;

/// <summary>A generated column. Width is the longest text form, used for Firebird's fixed-width external file.</summary>
public sealed record Column(string Name, string Type, int Width);

/// <summary>Filler columns are computed inside the database so that rows get a realistic width.</summary>
public sealed record Table(string Name, Column[] Columns, (string Definition, string Name, string Expression)[] Filler, bool Identity = true);

/// <summary>
/// Two designs over the same invented facts:
///   l_*  legacy-shaped: very wide rows, balance recalculated from history, few indexes, MAX+1 numbering
///   n_*  new design: narrow tables, append-only ledgers, derived balance, indexes for the measured questions
/// Names, columns and routines are our own. Column counts, indexed keys, the eight passes over history, the shared
/// lock row and the number of lookups per line follow a static reading of the ACIS structure (sources in README.md).
/// The order of the client's calls is a HYPOTHESIS, so these times are not the speed of ACIS.
/// </summary>
public static class Schema
{
    static Column Int(string n) => new(n, "integer", 11);
    static Column Big(string n) => new(n, "bigint", 19);
    static Column Num(string n, string type = "numeric(18,4)") => new(n, type, 21);
    static Column Date(string n) => new(n, "date", 10);
    static Column Text(string n, int w) => new(n, $"varchar({w})", w);

    static (string, string, string)[] Filler(int numbers, int integers, int texts)
    {
        var list = new List<(string, string, string)>();
        for (int k = 1; k <= numbers; k++)
            list.Add(($"num{k} numeric(18,4)", $"num{k}", k % 3 == 0 ? $"cast(mod(e.id * {k}, 9973) as numeric(18,4))" : "0"));
        for (int k = 1; k <= integers; k++)
            list.Add(($"int{k} integer", $"int{k}", k % 5 == 0 ? $"mod(e.id, {k + 2})" : "0"));
        for (int k = 1; k <= texts; k++)
            list.Add(($"txt{k} varchar(40)", $"txt{k}", k % 5 == 0 ? $"'TEXT ' || cast(mod(e.id, {k + 90}) as varchar(10))" : "null"));
        return [.. list];
    }

    public static readonly Table Items = new("items",
        [Int("id"), Text("code", 12), Text("name", 60), Text("unit", 4), Int("group_id"), Num("vat_rate", "numeric(5,2)"), Num("price"), Num("cost")],
        Filler(70, 40, 18));
    public static readonly Table Partners = new("partners",
        [Int("id"), Text("name", 60), Text("town", 30), Text("tax_no", 9), Int("group_id")], Filler(30, 40, 26));
    public static readonly Table Locations = new("locations", [Int("id"), Text("name", 40), Int("kind")], []);

    public static readonly Table[] Common = [Items, Partners, Locations];

    public static readonly Table[] Legacy =
    [
        new("l_header", [Big("id"), Int("kind_id"), Int("location_id"), Int("partner_id"), Int("doc_no"), Date("doc_date"),
            Int("pay_kind"), Num("total_net"), Num("total_vat"), Text("note", 60)], Filler(50, 50, 17)),
        new("l_line", [Big("id"), Big("header_id"), Int("item_id"), Int("tax_id"), Num("qty_in"), Num("qty_out"), Num("price_net"),
            Num("discount", "numeric(5,2)"), Num("vat_rate", "numeric(5,2)"), Num("price_gross"), Num("value_net"),
            Num("value_vat"), Num("cost")], Filler(70, 30, 15)),
        new("l_stock", [Big("id"), Int("item_id"), Int("location_id"), Num("qty"), Num("avg_cost")], Filler(50, 10, 4)),
        new("l_entry", [Big("id"), Big("order_id"), Text("account", 10), Int("partner_id"), Date("entry_date"), Num("debit"), Num("credit")],
            Filler(25, 20, 10)),
        new("l_salesbook", [Big("id"), Big("header_id"), Date("book_date"), Int("location_id"), Int("partner_id"),
            Num("vat_rate", "numeric(5,2)"), Num("base"), Num("vat")], Filler(12, 3, 2)),
        new("l_synclog", [Big("id"), Text("table_name", 31), Big("row_id"), Date("changed_on")], []),
    ];

    public static readonly Table[] New =
    [
        new("n_document", [Big("id"), Int("kind_id"), Int("location_id"), Int("partner_id"), Int("doc_year"), Int("doc_no"), Date("doc_date"),
            Int("pay_kind"), Num("total_net"), Num("total_vat"), Text("note", 60), Text("request_id", 36)], []),
        new("n_line", [Big("id"), Big("document_id"), Int("line_no"), Int("item_id"), Num("qty"), Num("price_net"),
            Num("discount", "numeric(5,2)"), Num("vat_rate", "numeric(5,2)"), Num("value_net"), Num("value_vat"), Num("cost")], []),
        new("n_movement", [Big("id"), Big("document_id"), Int("item_id"), Int("location_id"), Date("move_date"), Num("qty"), Num("amount")], []),
        new("n_balance", [Int("item_id"), Int("location_id"), Num("qty"), Num("amount")], [], Identity: false),
        new("n_entry", [Big("id"), Big("document_id"), Text("account", 10), Int("partner_id"), Date("entry_date"), Num("debit"), Num("credit")], []),
        new("n_salesbook", [Big("id"), Big("document_id"), Date("book_date"), Int("location_id"), Int("partner_id"),
            Num("vat_rate", "numeric(5,2)"), Num("base"), Num("vat")], []),
        new("n_counter", [Int("kind_id"), Int("location_id"), Int("doc_year"), Int("last_no")], [], Identity: false),
    ];

    /// <summary>Keys and indexes. The legacy set has only what constraints give ACIS on the matching tables.</summary>
    public static readonly string[] CommonKeys =
    [
        "alter table items add constraint pk_items primary key (id)",
        "alter table partners add constraint pk_partners primary key (id)",
        "alter table locations add constraint pk_locations primary key (id)",
    ];

    public static readonly string[] LegacyKeys =
    [
        "alter table l_header add constraint pk_l_header primary key (id)",
        "create index ix_l_header_kind on l_header (kind_id)",
        "alter table l_line add constraint pk_l_line primary key (id)",
        "create index ix_l_line_header on l_line (header_id)",
        "create index ix_l_line_item on l_line (item_id)",
        "create index ix_l_line_tax on l_line (tax_id)",
        "alter table l_stock add constraint pk_l_stock primary key (id)",
        "alter table l_entry add constraint pk_l_entry primary key (id)",
        "create index ix_l_entry_order on l_entry (order_id)",
        "create index ix_l_entry_partner on l_entry (partner_id)",
        "alter table l_salesbook add constraint pk_l_salesbook primary key (id)",
        "create index ix_l_salesbook_header on l_salesbook (header_id)",
        "alter table l_synclog add constraint pk_l_synclog primary key (id)",
    ];

    public static readonly string[] NewKeys =
    [
        "alter table n_document add constraint pk_n_document primary key (id)",
        "alter table n_document add constraint uq_n_document_no unique (kind_id, location_id, doc_year, doc_no)",
        "alter table n_document add constraint uq_n_document_request unique (request_id)",
        "alter table n_line add constraint pk_n_line primary key (id)",
        "alter table n_movement add constraint pk_n_movement primary key (id)",
        "create index ix_n_movement_card on n_movement (item_id, location_id, move_date, id)",
        "alter table n_balance add constraint pk_n_balance primary key (item_id, location_id)",
        "create index ix_n_balance_location on n_balance (location_id)",
        "alter table n_entry add constraint pk_n_entry primary key (id)",
        "create index ix_n_entry_account on n_entry (account, entry_date)",
        "create index ix_n_entry_date on n_entry (entry_date)",
        "alter table n_salesbook add constraint pk_n_salesbook primary key (id)",
        "create index ix_n_salesbook_date on n_salesbook (book_date)",
        "alter table n_counter add constraint pk_n_counter primary key (kind_id, location_id, doc_year)",
    ];

    /// <summary>
    /// What a suitable design differs in. Firebird cannot read an ascending index backwards, so newest-first questions
    /// need a descending one; it also creates an index for every foreign key by itself. PostgreSQL needs neither.
    /// </summary>
    public static IEnumerable<string> EngineKeys(bool firebird) =>
    [
        $"create {(firebird ? "descending " : "")}index ix_n_document_list on n_document (location_id, doc_date, id)",
        .. firebird ? ["create descending index ix_n_movement_last on n_movement (item_id, location_id, move_date, id)"]
            : new[] { "create index ix_n_line_document on n_line (document_id)", "create index ix_n_movement_document on n_movement (document_id)" },
        .. from f in ForeignKeys select $"alter table {f.Table} add constraint fk_{f.Table}_{f.Column} foreign key ({f.Column}) references {f.Target} (id)",
    ];

    static readonly (string Table, string Column, string Target)[] ForeignKeys =
    [
        ("n_document", "location_id", "locations"), ("n_document", "partner_id", "partners"),
        ("n_line", "document_id", "n_document"), ("n_line", "item_id", "items"),
        ("n_movement", "document_id", "n_document"), ("n_movement", "item_id", "items"),
        ("n_entry", "document_id", "n_document"), ("n_salesbook", "document_id", "n_document"),
    ];

    public static string Create(Table t)
    {
        var columns = t.Columns.Select(c =>
            $"{c.Name} {c.Type}" + (c.Name == "id" && t.Identity ? " generated by default as identity" : "")
            + (IsKeyColumn(t, c) ? " not null" : ""));
        return $"create table {t.Name} ({string.Join(", ", columns.Concat(t.Filler.Select(f => f.Definition)))})";
    }

    static bool IsKeyColumn(Table t, Column c) =>
        c.Name == "id" || t.Name is "n_balance" or "n_counter" || (t.Name == "n_document" && c.Name is "kind_id" or "location_id" or "doc_year" or "doc_no");

    /// <summary>Server-side behaviour of the legacy-shaped design, once per dialect.</summary>
    public static IEnumerable<string> Routines(bool firebird) => firebird ? FirebirdRoutines : PostgresRoutines;

    public const int LookupsPerInsert = 200, LookupsPerUpdate = 22;

    static readonly string[] FirebirdRoutines =
    [
        "create table n_change_log (id bigint generated by default as identity primary key, table_name varchar(31), row_id bigint, changed_at timestamp)",
        """
        create trigger n_items_au for items inactive after update position 1 as
        begin
          insert into n_change_log (table_name, row_id, changed_at) values ('items', new.id, current_timestamp);
        end
        """,
        "create table l_param (id integer not null primary key, val integer)",
        "execute block as declare i integer = 0; begin while (i < 1000) do begin insert into l_param values (:i, 0); i = i + 1; end end",
        "create table l_lock (id integer not null primary key, n integer)",
        "insert into l_lock values (1, 0)",
        $"""
        create trigger l_line_biu for l_line before insert or update position 0 as
        declare i integer = 0; declare v integer; declare n integer;
        begin
          if (inserting) then n = {LookupsPerInsert}; else n = {LookupsPerUpdate};
          while (i < n) do begin
            select val from l_param where id = mod(new.item_id + :i * 7, 1000) into v;
            i = i + 1;
          end
          new.value_net = cast(coalesce(new.qty_out, 0) * new.price_net * (100 - new.discount) / 100 as numeric(18,2));
          new.value_vat = cast(new.value_net * new.vat_rate / 100 as numeric(18,2));
        end
        """,
        """
        create trigger l_header_ai for l_header after insert position 0 as
        declare n integer;
        begin
          if (new.doc_no is null) then begin
            select coalesce(max(doc_no), 0) + 1 from l_header where kind_id = new.kind_id and location_id = new.location_id into n;
            update l_header set doc_no = :n where id = new.id;
          end
        end
        """,
        """
        create trigger l_items_au for items after update position 0 as
        declare n integer;
        begin
          select count(*) from l_synclog where table_name like 'ITEMS' and row_id = new.id into n;
          if (n = 0) then insert into l_synclog (table_name, row_id, changed_on) values ('ITEMS', new.id, current_date);
        end
        """,
        """
        create procedure l_refresh_stock (item integer, loc integer) as
        declare pass integer = 0; declare q numeric(18,4); declare c numeric(18,4);
        begin
          update l_lock set n = n + 1 where id = 1;
          while (pass < 8) do begin
            select sum(l.qty_in - l.qty_out), max(l.cost) from l_line l join l_header h on h.id = l.header_id
              where l.item_id = :item and h.location_id = :loc into q, c;
            pass = pass + 1;
          end
          update l_stock set qty = coalesce(:q, 0), avg_cost = coalesce(:c, 0) where item_id = :item and location_id = :loc;
        end
        """,
    ];

    static readonly string[] PostgresRoutines =
    [
        "create table n_change_log (id bigint generated by default as identity primary key, table_name varchar(31), row_id bigint, changed_at timestamp)",
        """
        create function n_items_au() returns trigger language plpgsql as $$
        begin
          insert into n_change_log (table_name, row_id, changed_at) values ('items', new.id, current_timestamp);
          return null;
        end $$
        """,
        "create trigger n_items_au after update on items for each row execute function n_items_au()",
        "alter table items disable trigger n_items_au",
        "create table l_param (id integer not null primary key, val integer)",
        "insert into l_param select g, 0 from generate_series(0, 999) g",
        "create table l_lock (id integer not null primary key, n integer)",
        "insert into l_lock values (1, 0)",
        $"""
        create function l_line_biu() returns trigger language plpgsql as $$
        declare v integer; n integer := case when tg_op = 'INSERT' then {LookupsPerInsert} else {LookupsPerUpdate} end;
        begin
          for i in 0 .. n - 1 loop
            select val into v from l_param where id = mod(new.item_id + i * 7, 1000);
          end loop;
          new.value_net := round(coalesce(new.qty_out, 0) * new.price_net * (100 - new.discount) / 100, 2);
          new.value_vat := round(new.value_net * new.vat_rate / 100, 2);
          return new;
        end $$
        """,
        "create trigger l_line_biu before insert or update on l_line for each row execute function l_line_biu()",
        """
        create function l_header_ai() returns trigger language plpgsql as $$
        begin
          if new.doc_no is null then
            update l_header set doc_no = (select coalesce(max(doc_no), 0) + 1 from l_header
              where kind_id = new.kind_id and location_id = new.location_id) where id = new.id;
          end if;
          return null;
        end $$
        """,
        "create trigger l_header_ai after insert on l_header for each row execute function l_header_ai()",
        """
        create function l_items_au() returns trigger language plpgsql as $$
        begin
          if (select count(*) from l_synclog where table_name like 'ITEMS' and row_id = new.id) = 0 then
            insert into l_synclog (table_name, row_id, changed_on) values ('ITEMS', new.id, current_date);
          end if;
          return null;
        end $$
        """,
        "create trigger l_items_au after update on items for each row execute function l_items_au()",
        """
        create procedure l_refresh_stock (item integer, loc integer) language plpgsql as $$
        declare q numeric(18,4); c numeric(18,4);
        begin
          update l_lock set n = n + 1 where id = 1;
          for pass in 1 .. 8 loop
            select sum(l.qty_in - l.qty_out), max(l.cost) into q, c from l_line l join l_header h on h.id = l.header_id
              where l.item_id = item and h.location_id = loc;
          end loop;
          update l_stock set qty = coalesce(q, 0), avg_cost = coalesce(c, 0) where item_id = item and location_id = loc;
        end $$
        """,
    ];
}
