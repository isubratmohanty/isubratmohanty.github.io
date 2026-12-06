import { useInView } from '../hooks/useInView';
import './Timeline.css';

const MILESTONES = [
  {
    year: '2024 — Present',
    title: 'Site Reliability Engineer',
    company: 'DataPoem',
    description:
      'Own reliability across 4+ AWS environments (~60 services) and lead 4–5 engineers across technical planning, mentoring, and delivery. Deployed a microservices platform to Amazon EKS in QA using CloudFormation, eksctl, Helmfile, and kubectl, and set up Grafana, Loki, and OpenTelemetry alongside ELK. Operate 500+ monthly ML runs and support 100+ monthly deployments. Contributed to ~60% lower MTTR across 70+ incidents, reduced AWS costs by ~30–40%, and secured a ~15% commercial discount.',
    highlights: ['Amazon EKS + IaC', 'Grafana / Loki / ELK', '500+ ML runs/mo', 'AWS cost ↓30–40%'],
  },
  {
    year: '2023 — 2024',
    title: 'Independent Cloud & DevOps Consultant',
    company: 'Freelance',
    description:
      'Delivered AWS hosting and deployments (EC2, S3, Route 53, IAM, ALB, CloudFront), Docker and Nginx setup, GitHub Actions and Jenkins CI/CD, Linux hardening, SSL/TLS, monitoring, and automated backups for confidential client applications.',
    highlights: ['AWS Hosting', 'Docker & Nginx', 'CI/CD', 'Linux & TLS'],
  },
  {
    year: '2022 — 2023',
    title: 'Senior Infrastructure Developer',
    company: 'Cognizant',
    description:
      'Maintained shared production infrastructure focused on availability, security, and compliance. Standardized AMI and Docker image pipelines, reducing environment drift by ~40%; automated vulnerability remediation and improved CI/CD reliability and deployment timelines by ~30%.',
    highlights: ['Infra drift ↓40%', 'CI/CD timelines ↓30%', 'Standardized images', 'Sprint Award ×2'],
  },
  {
    year: '2020 — 2021',
    title: 'DevOps Engineer',
    company: 'IBM',
    description:
      'Automated AWS provisioning with Ansible (~50% faster setup), built Jenkins and Maven CI/CD pipelines (~35% higher release frequency), implemented Nagios monitoring supporting 99.9% uptime, and supported Docker and Kubernetes workloads.',
    highlights: ['Setup time ↓50%', '99.9% uptime', 'Release freq ↑35%', 'Docker + K8s'],
  },
];

function MilestoneItem({ year, title, company, description, highlights, index }) {
  const [ref, inView] = useInView({ threshold: 0.2 });
  const side = index % 2 === 0 ? 'left' : 'right';

  return (
    <div
      ref={ref}
      className={`timeline__item timeline__item--${side} ${inView ? 'timeline__item--visible' : ''}`}
    >
      <div className="timeline__dot">
        <div className="timeline__dot-ring" />
      </div>
      <div className="timeline__card">
        <div className="timeline__card-header">
          <span className="timeline__year">{year}</span>
          <span className="timeline__company">{company}</span>
        </div>
        <h3 className="timeline__title">{title}</h3>
        <p className="timeline__desc">{description}</p>
        {highlights && (
          <div className="timeline__highlights">
            {highlights.map((h) => (
              <span key={h} className="timeline__highlight">{h}</span>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

export default function Timeline() {
  const [ref, inView] = useInView();

  return (
    <section id="experience" ref={ref} className={`timeline section-reveal ${inView ? 'is-visible' : ''}`}>
      <p className="section-title">Experience</p>
      <h2 className="section-heading">From DevOps to owning production stability</h2>
      <div className="timeline__track">
        <div className="timeline__line" />
        {MILESTONES.map((m, i) => (
          <MilestoneItem key={m.year + m.title} {...m} index={i} />
        ))}
      </div>
    </section>
  );
}
