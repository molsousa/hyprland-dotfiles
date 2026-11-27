#!/usr/bin/env python3
"""Converte um diagrama XML do dbmodel em um script DDL para PostgreSQL."""
import sys
import xml.etree.ElementTree as ET

NS = {'d': 'http://oxygene.sk/ns/diagram/1/'}

def parse(xml_path):
    root = ET.parse(xml_path).getroot()

    tables = {}
    for item in root.findall('.//d:item[@type="database-table"]', NS):
        tid = item.get('id')
        name = item.find('d:table/d:name', NS).text
        cols = []
        for col in item.findall('d:table/d:column-list/d:column', NS):
            cols.append({
                'name': col.find('d:name', NS).text,
                'type': col.find('d:data-type', NS).text,
                'required': col.find('d:required', NS).text == 'True',
                'pk': col.find('d:primary-key', NS).text == 'True',
            })
        tables[tid] = {'name': name, 'columns': cols}

    fks = []
    for rel in root.findall('.//d:item[@type="database-relationship"]', NS):
        rel_el = rel.find('d:relationship', NS)
        child_idx = int(rel_el.find('d:columns/d:child', NS).text)
        parent_idx = int(rel_el.find('d:columns/d:parent', NS).text)

        owners = [c.find('d:hub', NS).get('owner')
                  for c in rel.findall('d:line/d:connector-list/d:connector', NS)]
        if len(owners) != 2:
            print(f"-- AVISO: relacionamento {rel.get('id')} sem 2 conectores, ignorado",
                  file=sys.stderr)
            continue

        def try_orient(child_id, parent_id):
            """Retorna (child, parent) se os índices forem válidos e os nomes baterem."""
            cc = tables[child_id]['columns']
            pc = tables[parent_id]['columns']
            if child_idx >= len(cc) or parent_idx >= len(pc):
                return None
            if cc[child_idx]['name'] != pc[parent_idx]['name']:
                return None
            return child_id, parent_id

        orient = try_orient(owners[0], owners[1]) or try_orient(owners[1], owners[0])
        if orient is None:
            print(f"-- AVISO: relacionamento {rel.get('id')} não resolvido, ignorado",
                  file=sys.stderr)
            continue
        child_id, parent_id = orient

        fk_col = tables[child_id]['columns'][child_idx]
        pk_col = tables[parent_id]['columns'][parent_idx]

        fks.append({
            'child_table':   tables[child_id]['name'],
            'fk_column':     fk_col['name'],
            'parent_table':  tables[parent_id]['name'],
            'parent_column': pk_col['name'],
        })

    return tables, fks


def to_sql(tables, fks):
    out = []
    for t in tables.values():
        pk_cols = [c['name'] for c in t['columns'] if c['pk']]
        defs = []
        for c in t['columns']:
            line = f"    {c['name']} {c['type']}"
            # PK simples: marca inline. PK composta: constraint no final.
            if c['pk'] and len(pk_cols) == 1:
                line += " PRIMARY KEY"
            elif c['required'] and not c['pk']:
                line += " NOT NULL"
            defs.append(line)

        if len(pk_cols) > 1:
            defs.append(f"    PRIMARY KEY ({', '.join(pk_cols)})")
        if not pk_cols:
            out.append(f"-- AVISO: tabela {t['name']} não tem PRIMARY KEY no diagrama")

        out.append(f"CREATE TABLE {t['name']} (")
        out.append(",\n".join(defs))
        out.append(");\n")

    for fk in fks:
        cname = f"fk_{fk['child_table']}_{fk['fk_column']}"
        out.append(
            f"ALTER TABLE {fk['child_table']} ADD CONSTRAINT {cname}\n"
            f"    FOREIGN KEY ({fk['fk_column']}) "
            f"REFERENCES {fk['parent_table']} ({fk['parent_column']});\n"
        )
    return "\n".join(out)


if __name__ == '__main__':
    if len(sys.argv) != 2:
        print("Uso: dbmodel2sql.py <arquivo.xml>", file=sys.stderr)
        sys.exit(1)
    tables, fks = parse(sys.argv[1])
    print(to_sql(tables, fks))
