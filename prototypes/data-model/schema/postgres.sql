-- PostgreSQL only: what the portable file cannot say. Firebird needs its own version of this file.

CREATE FUNCTION refuse_change() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION '% is append-only', TG_TABLE_NAME USING ERRCODE = 'integrity_constraint_violation';
END $$;

CREATE TRIGGER stock_movement_append_only BEFORE UPDATE OR DELETE ON stock_movement
    FOR EACH ROW EXECUTE FUNCTION refuse_change();
CREATE TRIGGER stock_movement_no_truncate BEFORE TRUNCATE ON stock_movement
    FOR EACH STATEMENT EXECUTE FUNCTION refuse_change();

-- PostgreSQL does not index foreign keys by itself; Firebird does.
CREATE INDEX ix_document_partner ON document (partner_id);
CREATE INDEX ix_document_reverses ON document (reverses_document_id);
CREATE INDEX ix_document_link_to ON document_link (to_document_id);
CREATE INDEX ix_stock_movement_document ON stock_movement (document_id);
CREATE INDEX ix_stock_reservation_site ON stock_reservation (site_id, item_id);
CREATE INDEX ix_price_list_entry_item ON price_list_entry (item_id);
