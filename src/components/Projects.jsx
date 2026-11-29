import { useInView } from '../hooks/useInView';
import { useTilt } from '../hooks/useTilt';
import { FiDatabase, FiShield, FiDollarSign, FiLock, FiLayers, FiServer } from 'react-icons/fi';
import './Projects.css';

const PROJECTS = [
  {
    title: 'Amazon EKS Migration & Observability',
    description:
      'Migrated a microservices platform to Amazon EKS using CloudFormation, eksctl, Kubernetes, Helmfile, and kubectl with private AWS Client VPN access and authenticated APIs. Configured Grafana, Loki, and OpenTelemetry observability alongside ELK.',
    tags: ['Amazon EKS', 'CloudFormation', 'Helmfile', 'Grafana / Loki'],
    icon: FiServer,
    color: '#38bdf8',
    status: 'Shipped',
  },
  {
    title: 'Production MongoDB Migration',
    description:
      'Migrated production MongoDB from an incompatible, unpatched version on an undersized instance to a production-grade setup with io2 volumes. Hardened security, tested, and moved data live. Queries dropped from 2–3 minutes to 15–20 seconds.',
    tags: ['MongoDB', 'AWS', 'Performance', 'Migration'],
    icon: FiDatabase,
    color: '#22c55e',
    status: 'Shipped',
  },
  {
    title: 'Security Incident Response & Hardening',
    description:
      'Responded to malicious traffic affecting a public data endpoint and led containment, network blocking, credential rotation, application configuration updates, and migration to private connectivity with no data loss.',
    tags: ['Incident Response', 'Security', 'Networking', 'AWS'],
    icon: FiShield,
    color: '#f87171',
    status: 'Incident resolved',
  },
  {
    title: 'AWS Cost Optimization — 30–40% cost reduction',
    description:
      'Reduced AWS infrastructure expenditure by ~30–40% through rightsizing, workload optimization, unused-resource cleanup, and lifecycle controls, plus a ~15% AWS commercial discount.',
    tags: ['Cost Optimization', 'EC2', 'S3', 'FinOps'],
    icon: FiDollarSign,
    color: '#f59e0b',
    status: 'Shipped',
  },
  {
    title: 'Private Application Access with AWS Client VPN',
    description:
      'Implemented AWS Client VPN with Microsoft Entra ID SSO, moving ~20 internal applications from public access to controlled VPN/private connectivity while restructuring VPC routing, subnets, Security Groups, load balancing, DNS, and application access.',
    tags: ['AWS Client VPN', 'Entra ID', 'VPC', 'Security'],
    icon: FiLock,
    color: '#a855f7',
    status: 'Shipped',
  },
  {
    title: 'ML Training & Workflow Platform',
    description:
      'Operate 500+ monthly ML training runs (~10–15 concurrent training workloads overall; GPU training runs on Amazon SageMaker, 6-hour to 4-day runs), with Temporal orchestration and AWS Batch (~20–30 concurrent CPU jobs).',
    tags: ['SageMaker', 'Temporal', 'AWS Batch', 'ML Platform'],
    icon: FiLayers,
    color: '#ff3621',
    status: 'Shipped',
  },
];

function ProjectCard({ project, index }) {
  const tiltRef = useTilt();
  const { title, description, tags, icon: Icon, color, status } = project;

  return (
    <li ref={tiltRef} className="projects__card">
      <div className="projects__card-header">
        <div className="projects__icon-wrap" style={{ background: `${color}15`, borderColor: `${color}30` }}>
          <Icon style={{ color }} />
        </div>
        <div className="projects__card-meta">
          {status && (
            <span
              className="projects__status"
              style={status === 'Incident resolved' ? { color: '#f87171', borderColor: 'rgba(248,113,113,0.3)' } : undefined}
            >
              {status}
            </span>
          )}
        </div>
      </div>
      <span className="projects__number">{String(index + 1).padStart(2, '0')}</span>
      <h3 className="projects__title">{title}</h3>
      <p className="projects__desc">{description}</p>
      <ul className="projects__tags">
        {tags.map((tag) => (
          <li key={tag} className="projects__tag">{tag}</li>
        ))}
      </ul>
    </li>
  );
}

export default function Projects() {
  const [ref, inView] = useInView();

  return (
    <section id="projects" ref={ref} className={`projects section-reveal ${inView ? 'is-visible' : ''}`}>
      <p className="section-title">Projects</p>
      <h2 className="section-heading">Production problems I've solved</h2>
      <p className="projects__intro">
        Six selected examples of production work across Kubernetes, observability, reliability,
        security, performance, cloud efficiency, and ML platform operations.
      </p>
      <ul className="projects__grid">
        {PROJECTS.map((project, i) => (
          <ProjectCard key={project.title} project={project} index={i} />
        ))}
      </ul>
    </section>
  );
}
