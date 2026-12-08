import * as cdk from 'aws-cdk-lib';
import * as ec2 from 'aws-cdk-lib/aws-ec2';
import * as ecs from 'aws-cdk-lib/aws-ecs';
import * as ecsPatterns from 'aws-cdk-lib/aws-ecs-patterns';
import * as secretsmanager from 'aws-cdk-lib/aws-secretsmanager';
import { Construct } from 'constructs';

interface ComputeStackProps extends cdk.StackProps {
  vpc: ec2.Vpc;
  dbSecretArn: string;
  dbEndpoint: string;
}

export class ComputeStack extends cdk.Stack {
  public readonly apiUrl: string;

  constructor(scope: Construct, id: string, props: ComputeStackProps) {
    super(scope, id, props);

    const cluster = new ecs.Cluster(this, 'LlmEvalCluster', {
      vpc: props.vpc,
      clusterName: 'llm-eval-cluster',
    });

    const dbSecret = secretsmanager.Secret.fromSecretCompleteArn(this, 'DbSecret', props.dbSecretArn);

    const service = new ecsPatterns.ApplicationLoadBalancedFargateService(this, 'LlmEvalApiService', {
      cluster,
      cpu: 256,
      memoryLimitMiB: 512,
      desiredCount: 1,
      publicLoadBalancer: true,
      taskImageOptions: {
        image: ecs.ContainerImage.fromAsset('../backend'),
        containerPort: 8000,
        environment: {
          DB_HOST: props.dbEndpoint,
          DB_NAME: 'llm_eval',
          MOCK_MODE: 'true',
          CORS_ORIGINS: '*',
          // DATABASE_URL is composed at runtime in a real deployment; shown here as a placeholder pattern.
          DATABASE_URL: `postgresql+psycopg2://postgres:postgres@${props.dbEndpoint}:5432/llm_eval`,
        },
        secrets: {
          // In production, inject the real password/URL via Secrets Manager.
          DB_PASSWORD: ecs.Secret.fromSecretsManager(dbSecret, 'password'),
        },
      },
    });

    service.targetGroup.configureHealthCheck({
      path: '/health',
      healthyHttpCodes: '200',
    });

    this.apiUrl = `http://${service.loadBalancer.loadBalancerDnsName}`;

    new cdk.CfnOutput(this, 'ApiUrl', { value: this.apiUrl });
    new cdk.CfnOutput(this, 'LoadBalancerDns', { value: service.loadBalancer.loadBalancerDnsName });
  }
}
