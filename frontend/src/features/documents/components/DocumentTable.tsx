/** Ab mittlerer Breite eine Tabelle, darunter eine Liste mit denselben Angaben. */

import { Fragment } from "react";
import { Link, useNavigate } from "react-router-dom";
import { staggerProps } from "@/components/ui/motion";
import type { GroupSection } from "@/features/documents/groups";
import type { DocumentItem } from "@/features/documents/types";
import { cn } from "@/lib/cn";
import { formatDate } from "@/lib/format";
import { DocumentListItem } from "./DocumentListItem";
import { Thumb } from "./Thumb";

interface DocumentTableProps {
  sections: GroupSection[];
  intro: boolean;
  /** Adresse dieser Liste, für „Zurück zur Liste“ */
  address: string;
}

const COLUMNS = [
  { label: "Titel", className: "" },
  { label: "Typ", className: "w-36" },
  { label: "Absender", className: "w-44 lg:w-48" },
  { label: "Person", className: "hidden w-40 lg:table-cell" },
  { label: "Datum", className: "w-24 text-right" },
];

function GroupTitle({ section }: { section: GroupSection }) {
  return (
    <>
      <span className="font-serif text-[1.0625rem] font-medium">{section.title}</span>{" "}
      <span className="num ml-1 text-[0.867rem] font-normal text-muted">{section.amount}</span>
    </>
  );
}

export function DocumentTable({ sections, intro, address }: DocumentTableProps) {
  return (
    <>
      <table className="hidden w-full border-collapse text-left md:table">
        <thead>
          <tr className="border-b border-line-strong">
            <th scope="col" className="label w-14 py-2 font-medium">
              <span className="sr-only">Vorschau</span>
            </th>
            {COLUMNS.map(({ label, className }) => (
              <th key={label} scope="col" className={cn("label py-2 font-medium", className)}>
                {label}
              </th>
            ))}
          </tr>
        </thead>
        {sections.map((section) => (
          <tbody key={section.key}>
            {section.title !== null && (
              <tr className="border-b border-line">
                <th scope="rowgroup" colSpan={COLUMNS.length + 1} className="pb-2 pt-6">
                  <GroupTitle section={section} />
                </th>
              </tr>
            )}
            {section.documents.map((document, index) => (
              <DocumentRow
                key={document.id}
                document={document}
                intro={intro}
                index={section.start + index}
                address={address}
              />
            ))}
          </tbody>
        ))}
      </table>

      <div className="border-t border-line-strong md:hidden">
        {sections.map((section) => (
          <Fragment key={section.key}>
            {section.title !== null && (
              <h2 className="border-b border-line pb-2 pt-5">
                <GroupTitle section={section} />
              </h2>
            )}
            <ul>
              {section.documents.map((document, index) => (
                <DocumentListItem
                  key={document.id}
                  document={document}
                  intro={intro}
                  index={section.start + index}
                  address={address}
                />
              ))}
            </ul>
          </Fragment>
        ))}
      </div>
    </>
  );
}

interface DocumentRowProps {
  document: DocumentItem;
  intro: boolean;
  index: number;
  address: string;
}

function DocumentRow({ document, intro, index, address }: DocumentRowProps) {
  const navigate = useNavigate();
  const state = { list: address };
  return (
    <tr
      {...staggerProps(intro, index)}
      onClick={() => void navigate(`/dokumente/${document.id}`, { state })}
      className={cn(
        "cursor-pointer border-b border-line transition-colors duration-150 hover:bg-surface",
        intro && "stagger-in",
      )}
    >
      <td className="py-2.5 pr-3">
        <Thumb documentId={document.id} />
      </td>
      <td className="max-w-0 py-2.5 pr-4">
        <Link
          to={`/dokumente/${document.id}`}
          state={state}
          onClick={(event) => event.stopPropagation()}
          className="block truncate font-medium hover:text-accent"
        >
          {document.title}
        </Link>
        <span className="num block truncate text-[0.8rem] text-faint">{document.original_file_name ?? "–"}</span>
      </td>
      <td className="py-2.5 pr-4 text-muted">{document.document_type ?? "–"}</td>
      <td className="max-w-0 truncate py-2.5 pr-4 text-muted">{document.correspondent ?? "–"}</td>
      <td className="hidden max-w-0 truncate py-2.5 pr-4 text-muted lg:table-cell">
        {document.persons.join(", ") || "–"}
      </td>
      <td className="num py-2.5 text-right text-[0.867rem] text-muted">{formatDate(document.created)}</td>
    </tr>
  );
}
