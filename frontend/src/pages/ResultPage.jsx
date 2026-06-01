import { useParams } from "react-router-dom";

const SKILL_GROUPS = [
  ["languages", "Ngôn ngữ"],
  ["frameworks", "Frameworks"],
  ["databases", "Cơ sở dữ liệu"],
  ["cloud_devops", "Cloud / DevOps"],
  ["tools", "Công cụ"],
  ["other", "Khác"],
];

function TagList({ items }) {
  if (!items?.length) {
    return <p className="text-sm text-slate-500">Chưa có dữ liệu.</p>;
  }

  return (
    <ul className="flex flex-wrap gap-2">
      {items.map((item) => (
        <li
          className="rounded-full bg-emerald-50 px-3 py-1 text-sm font-medium text-emerald-800"
          key={item}
        >
          {item}
        </li>
      ))}
    </ul>
  );
}

export default function ResultPage({ uploadState }) {
  const { analysisId } = useParams();
  const result = uploadState.result;
  const cvJson = result?.cv_json;
  const contact = cvJson?.contact || {};
  const experience = cvJson?.experience || [];
  const projects = cvJson?.projects || [];
  const hasError = result?.status === "error" || Boolean(uploadState.error);

  function handleRetry() {
    void uploadState.retry();
  }

  return (
    <main className="min-h-screen bg-slate-50 text-slate-950">
      <section className="mx-auto max-w-5xl px-6 py-10">
        <p className="text-sm font-semibold uppercase tracking-wide text-emerald-700">
          Resume Critique IT
        </p>
        <h1 className="mt-3 text-3xl font-bold tracking-tight">
          Kết quả phân tích CV
        </h1>
        <p className="mt-2 text-sm text-slate-600">
          Mã phân tích: {result?.analysis_id || analysisId}
        </p>

        {hasError ? (
          <section
            className="mt-8 rounded-lg border border-red-200 bg-red-50 p-5 text-red-950"
            role="alert"
          >
            <h2 className="text-xl font-semibold">
              Không thể hiển thị kết quả phân tích CV.
            </h2>
            <p className="mt-2 text-sm">
              {uploadState.error || "Đã xảy ra lỗi khi phân tích CV."}
            </p>
            <button
              className="mt-4 inline-flex h-10 items-center justify-center rounded-lg bg-red-700 px-4 text-sm font-semibold text-white transition hover:bg-red-800"
              onClick={handleRetry}
              type="button"
            >
              Thử lại
            </button>
          </section>
        ) : !cvJson ? (
          <section className="mt-8 rounded-lg border border-slate-200 bg-white p-5">
            <h2 className="text-xl font-semibold">Chưa có dữ liệu CV</h2>
            <p className="mt-2 text-slate-700">
              Kết quả phân tích chưa có nội dung CV để hiển thị.
            </p>
          </section>
        ) : (
          <div className="mt-8 space-y-8">
            <section className="rounded-lg border border-slate-200 bg-white p-5">
              <h2 className="text-xl font-semibold">Thông tin ứng viên</h2>
              <dl className="mt-4 grid gap-4 sm:grid-cols-2">
                <div>
                  <dt className="text-sm font-medium text-slate-500">Họ tên</dt>
                  <dd className="mt-1 text-base font-semibold">
                    {contact.name || "Chưa có dữ liệu"}
                  </dd>
                </div>
                <div>
                  <dt className="text-sm font-medium text-slate-500">Email</dt>
                  <dd className="mt-1 text-base font-semibold">
                    {contact.email || "Chưa có dữ liệu"}
                  </dd>
                </div>
              </dl>
            </section>

            <section>
              <h2 className="text-xl font-semibold">Kỹ năng</h2>
              <div className="mt-4 grid gap-4 md:grid-cols-2">
                {SKILL_GROUPS.map(([key, label]) => (
                  <section
                    className="rounded-lg border border-slate-200 bg-white p-4"
                    key={key}
                  >
                    <h3 className="text-base font-semibold">{label}</h3>
                    <div className="mt-3">
                      <TagList items={cvJson.skills?.[key]} />
                    </div>
                  </section>
                ))}
              </div>
            </section>

            <section className="grid gap-4 md:grid-cols-2">
              <div className="rounded-lg border border-dashed border-slate-300 bg-white p-5">
                <h2 className="text-xl font-semibold">Điểm số</h2>
                <p className="mt-2 text-slate-700">Sắp ra mắt...</p>
              </div>
              <div className="rounded-lg border border-dashed border-slate-300 bg-white p-5">
                <h2 className="text-xl font-semibold">Phản hồi</h2>
                <p className="mt-2 text-slate-700">
                  Phần phản hồi sẽ được bổ sung ở giai đoạn sau.
                </p>
              </div>
            </section>

            <section>
              <h2 className="text-xl font-semibold">Kinh nghiệm</h2>
              {experience.length ? (
                <ol className="mt-4 space-y-4">
                  {experience.map((item, index) => (
                    <li
                      className="rounded-lg border border-slate-200 bg-white p-5"
                      key={`${item.title}-${item.company}-${index}`}
                    >
                      <h3 className="text-lg font-semibold">{item.title}</h3>
                      <p className="mt-1 text-slate-700">{item.company}</p>
                      <div className="mt-3">
                        <TagList items={item.tech_stack} />
                      </div>
                      {item.bullet_points?.length ? (
                        <ul className="mt-4 list-disc space-y-2 pl-5 text-slate-700">
                          {item.bullet_points.map((point) => (
                            <li key={point}>{point}</li>
                          ))}
                        </ul>
                      ) : null}
                    </li>
                  ))}
                </ol>
              ) : (
                <p className="mt-3 text-slate-600">
                  Chưa có kinh nghiệm được trích xuất.
                </p>
              )}
            </section>

            <section>
              <h2 className="text-xl font-semibold">Dự án</h2>
              {projects.length ? (
                <ol className="mt-4 space-y-4">
                  {projects.map((project, index) => (
                    <li
                      className="rounded-lg border border-slate-200 bg-white p-5"
                      key={`${project.name}-${index}`}
                    >
                      <h3 className="text-lg font-semibold">{project.name}</h3>
                      <p className="mt-2 text-slate-700">
                        {project.description}
                      </p>
                      <div className="mt-3">
                        <TagList items={project.tech_stack} />
                      </div>
                      <div className="mt-4 flex flex-wrap gap-3 text-sm font-medium text-emerald-700">
                        {project.github_url ? (
                          <a href={project.github_url}>GitHub</a>
                        ) : null}
                        {project.live_url ? (
                          <a href={project.live_url}>Bản chạy thử</a>
                        ) : null}
                      </div>
                    </li>
                  ))}
                </ol>
              ) : (
                <p className="mt-3 text-slate-600">
                  Chưa có dự án được trích xuất.
                </p>
              )}
            </section>
          </div>
        )}
      </section>
    </main>
  );
}
