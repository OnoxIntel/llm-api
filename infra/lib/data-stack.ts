import * as cdk from 'aws-cdk-lib';
import * as ec2 from 'aws-cdk-lib/aws-ec2';
import * as rds from 'aws-cdk-lib/aws-rds';
import { Construct } from 'constructs';

interface DataStackProps extends cdk.StackProps {
  vpc: ec2.Vpc;
}

export class DataStack extends cdk.Stack {
  public readonly dbSecretArn: string;
  public readonly dbEndpoint: string;

  constructor(scope: Construct, id: string, props: DataStackProps) {
    super(scope, id, props);

    const db = new rds.DatabaseInstance(this, 'LlmEvalPostgres', {
      engine: rds.DatabaseInstanceEngine.postgres({ version: rds.PostgresEngineVersion.VER_16_4 }),
      vpc: props.vpc,
      vpcSubnets: { subnetType: ec2.SubnetType.PRIVATE_ISOLATED },
      instanceType: ec2.InstanceType.of(ec2.InstanceClass.T4G, ec2.InstanceSize.MICRO),
      allocatedStorage: 20,
      maxAllocatedStorage: 100,
      databaseName: 'llm_eval',
      credentials: rds.Credentials.fromGeneratedSecret('postgres'),
      multiAz: false,
      publiclyAccessible: false,
      deletionProtection: false,
      removalPolicy: cdk.RemovalPolicy.DESTROY,
      backupRetention: cdk.Duration.days(1),
    });

    this.dbSecretArn = db.secret?.secretArn ?? '';
    this.dbEndpoint = db.dbInstanceEndpointAddress;

    new cdk.CfnOutput(this, 'DbEndpoint', { value: this.dbEndpoint });
    new cdk.CfnOutput(this, 'DbSecretArn', { value: this.dbSecretArn });
  }
}
