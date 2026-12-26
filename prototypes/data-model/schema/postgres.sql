-- PostgreSQL only: what the portable file cannot say. Firebird needs its own version of this file.
-- The loader runs it after the data, because it closes posted documents.

CREATE FUNCTION refuse_change() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION '% on % is refused: correct it with a new document', TG_OP, TG_TABLE_NAME
        USING ERRCODE = 'integrity_constraint_violation';
END $$;

-- Lines, discounts, movements and reservations of a posted document cannot be added, changed or removed, so
-- posting writes them first and sets the status last. The document is locked, because another session may
-- be posting it at the same moment.
CREATE FUNCTION refuse_posted_line() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE
    touched BIGINT[] := '{}';
    closed BOOLEAN;
BEGIN
    IF TG_TABLE_NAME <> 'document_line_discount' THEN
        IF TG_OP <> 'INSERT' THEN touched := touched || OLD.document_id; END IF;
        IF TG_OP <> 'DELETE' THEN touched := touched || NEW.document_id; END IF;
    ELSE
        IF TG_OP <> 'INSERT' THEN touched := touched || (SELECT document_id FROM document_line WHERE id = OLD.document_line_id); END IF;
        IF TG_OP <> 'DELETE' THEN touched := touched || (SELECT document_id FROM document_line WHERE id = NEW.document_line_id); END IF;
    END IF;
    SELECT bool_or(d.status = 'POSTED') INTO closed
      FROM (SELECT status FROM document WHERE id = ANY (touched) ORDER BY id FOR SHARE) d;
    IF closed THEN
        RAISE EXCEPTION '% on % of a posted document is refused', TG_OP, TG_TABLE_NAME
            USING ERRCODE = 'integrity_constraint_violation';
    END IF;
    RETURN COALESCE(NEW, OLD);
END $$;

CREATE TRIGGER document_posted_is_closed BEFORE UPDATE OR DELETE ON document
    FOR EACH ROW WHEN (OLD.status = 'POSTED') EXECUTE FUNCTION refuse_change();
CREATE TRIGGER document_line_posted_is_closed BEFORE INSERT OR UPDATE OR DELETE ON document_line
    FOR EACH ROW EXECUTE FUNCTION refuse_posted_line();
CREATE TRIGGER document_line_discount_posted_is_closed BEFORE INSERT OR UPDATE OR DELETE ON document_line_discount
    FOR EACH ROW EXECUTE FUNCTION refuse_posted_line();
CREATE TRIGGER stock_movement_append_only BEFORE UPDATE OR DELETE ON stock_movement
    FOR EACH ROW EXECUTE FUNCTION refuse_change();
CREATE TRIGGER stock_reservation_append_only BEFORE UPDATE OR DELETE ON stock_reservation
    FOR EACH ROW EXECUTE FUNCTION refuse_change();
CREATE TRIGGER stock_movement_posted_is_closed BEFORE INSERT ON stock_movement
    FOR EACH ROW EXECUTE FUNCTION refuse_posted_line();
CREATE TRIGGER stock_reservation_posted_is_closed BEFORE INSERT ON stock_reservation
    FOR EACH ROW EXECUTE FUNCTION refuse_posted_line();
CREATE TRIGGER document_no_truncate BEFORE TRUNCATE ON document
    FOR EACH STATEMENT EXECUTE FUNCTION refuse_change();
CREATE TRIGGER document_line_no_truncate BEFORE TRUNCATE ON document_line
    FOR EACH STATEMENT EXECUTE FUNCTION refuse_change();
CREATE TRIGGER document_line_discount_no_truncate BEFORE TRUNCATE ON document_line_discount
    FOR EACH STATEMENT EXECUTE FUNCTION refuse_change();
CREATE TRIGGER stock_movement_no_truncate BEFORE TRUNCATE ON stock_movement
    FOR EACH STATEMENT EXECUTE FUNCTION refuse_change();
CREATE TRIGGER stock_reservation_no_truncate BEFORE TRUNCATE ON stock_reservation
    FOR EACH STATEMENT EXECUTE FUNCTION refuse_change();

-- PostgreSQL does not index foreign keys by itself; Firebird does.
CREATE INDEX ix_document_partner ON document (partner_id);
CREATE INDEX ix_document_link_to ON document_link (to_document_id);
CREATE INDEX ix_stock_movement_document ON stock_movement (document_id);
CREATE INDEX ix_stock_reservation_site ON stock_reservation (site_id, item_id);
CREATE INDEX ix_price_list_entry_item ON price_list_entry (item_id);
CREATE INDEX ix_price_rule_place ON price_rule (site_id, audience, scope, valid_to);
CREATE INDEX ix_price_rule_partner ON price_rule (partner_id);
CREATE INDEX ix_price_rule_item ON price_rule (item_id);
CREATE INDEX ix_open_item_partner ON open_item (partner_id, kind);
CREATE INDEX ix_open_item_order ON open_item (order_document_id);
