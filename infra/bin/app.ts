#!/usr/bin/env node
import 'source-map-support/register';
import * as cdk from 'aws-cdk-lib';
import { NetworkStack } from '../lib/network-stack';
import { DataStack } from '../lib/data-stack';
import { ComputeStack } from '../lib/compute-stack';
import { FrontendStack } from '../lib/frontend-stack';

const app = new cdk.App();

const env = {
  account: process.env.CDK_DEFAULT_ACCOUNT,
  region: process.env.CDK_DEFAULT_REGION || 'us-east-1',
};

const network = new NetworkStack(app, 'LlmEvalNetworkStack', { env });
const data = new DataStack(app, 'LlmEvalDataStack', { env, vpc: network.vpc });
const compute = new ComputeStack(app, 'LlmEvalComputeStack', {
  env,
  vpc: network.vpc,
  dbSecretArn: data.dbSecretArn,
  dbEndpoint: data.dbEndpoint,
});
new FrontendStack(app, 'LlmEvalFrontendStack', { env, apiUrl: compute.apiUrl });

app.synth();
