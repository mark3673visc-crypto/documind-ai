import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

/**
 * Renders model/document-derived Markdown safely: raw HTML is not rendered
 * (react-markdown default), unsafe URLs are stripped by the default urlTransform,
 * and links never navigate the app window.
 */
export function Markdown({ children }: { children: string }) {
  return (
    <div className="prose-answer text-sm leading-relaxed">
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        components={{
          a: ({ href, children: text }) => (
            <a
              href={href}
              target="_blank"
              rel="noopener noreferrer nofollow"
              className="text-primary underline underline-offset-2"
            >
              {text}
            </a>
          ),
          img: () => null,
        }}
      >
        {children}
      </ReactMarkdown>
    </div>
  );
}
