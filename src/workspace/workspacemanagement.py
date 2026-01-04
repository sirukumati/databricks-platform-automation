import inspect
import os
import json
from databricks.sdk.service.compute import ListClustersFilterBy, ClusterSource
from databricks.sdk import WorkspaceClient
from databricks.sdk.service.iam import PermissionLevel
from databricks.sdk.service.iam import AccessControlRequest
from databricks.sdk.service.catalog import PermissionsChange, Privilege, SecurableType, CatalogInfo, PermissionsList, SchemaInfo
from core.utils import utils
import logging
logger = logging.getLogger('databricks.sdk')

class workspace:
    def __init__(self, workpace_client: WorkspaceClient, env):
        self.workspaceclient = workpace_client
        self.env = env
        
    def getclusters(self) -> list[str]:
        listClusterFilter = ListClustersFilterBy(
            cluster_sources=[ClusterSource.API, ClusterSource.UI])
        clusterlist = []
        for cluster in self.workspaceclient.clusters.list(filter_by=listClusterFilter):
            clusterlist.append(cluster.cluster_id)
        return clusterlist

    def getjobs(self) -> list[str]:
        """
        Returns the list of jobs available in the workspace
        :returns: :list jobids
        """
        jobs = self.workspaceclient.jobs.list(expand_tasks=False)
        list_jobids = []
        if jobs:
            for job in jobs:
                list_jobids.append(str(job.job_id))
        return list_jobids

    def getclusterpolicies(self) -> list[str]:
        policies = self.workspaceclient.cluster_policies.list()
        list_policyids = []
        if policies:
            for policy in policies:
                list_policyids.append(policy.policy_id)
        return list_policyids
   
    def getnotebooks(self) -> list[str]:
        # type: ignore
        notebook_list = []
        for path in utils.return_notebookpaths():
            notebook_list.extend(notebook.object_id for notebook in self.workspaceclient.workspace.list(path, recursive=True))
        return notebook_list

    def getpipelines(self) -> list[str]:
        # type: ignore
        return [pipeline.pipeline_id for pipeline in self.workspaceclient.pipelines.list_pipelines()]

    def getinstancepools(self) -> list[str]:
        # type: ignore
        return [instancepool.instance_pool_id for instancepool in self.workspaceclient.instance_pools.list()]

    def getwarehouses(self) -> list[str]:
        # type: ignore
        return [warehouse.id for warehouse in self.workspaceclient.warehouses.list()]

    def getalerts(self) -> list[str]:
        # type: ignore
        return [alert.id for alert in self.workspaceclient.alerts.list()]

    def getrepos(self) -> list[str]:
        # type: ignore
        return [repo.id for repo in self.workspaceclient.repos.list()]

    def getdashboards(self) -> list[str]:
        # type: ignore
        return [dashboard.id for dashboard in self.workspaceclient.dashboards.list()]
    
    def getdirectories(self) -> list[str]:
        return [directory.object_id for directory in self.workspaceclient.workspace.list(path="/") if directory.object_type.value == 'DIRECTORY' and directory.path != '/Shared']
    
    def getcatalogs(self) -> list[str]:
       return [catalog.name for catalog in self.workspaceclient.catalogs.list()]
    
    def getschemas(self, cname: str) -> list[str]:
        return [schema.name for schema in self.workspaceclient.schemas.list(catalog_name=cname) if schema.name not in ['information_schema', 'dummy', 'default', 'manual'] and not schema.name.endswith('test')]
    def assign_permissions_to_group(self, resource_group_name: str, object_type: str, list_object_id: list[str], permission_level: PermissionLevel):
        try:
            logger.info(
                f"Creating the access control request to update the permissions for resource group with name : {resource_group_name}")
            acl_request = AccessControlRequest(group_name=resource_group_name,
                                               permission_level=permission_level
                                               )
            try:
                for object_id in list_object_id:
                    self.workspaceclient.permissions.update(request_object_type=object_type,
                                                            request_object_id=object_id,
                                                            access_control_list=[acl_request])
                    logger.info(
                        f"Successfully updated the permissions on resource with ID {object_id} providing {permission_level} to resource group {resource_group_name}")
            except Exception as ex:
                logging.info(f"Error occurred in class: {self.__class__.__name__} method: {inspect.currentframe().f_code.co_name} with Error: {ex}")
        except Exception as ex:
            logger.error(
                f"Error occurred in class: {self.__class__.__name__} method: {inspect.currentframe().f_code.co_name} with Error: {ex}")
        return

    def assign_grants_to_group(self, group_name: str, securable_name: str, securable_type: SecurableType, privileges: list[Privilege]) -> list[PermissionsList]:

        try:
            logger.info(
                f"Creating the permissions change to update the grants on {securable_type} {securable_name} for group {group_name}")
            permissions_change = PermissionsChange()
            permissions_change.add = privileges
            permissions_change.principal = group_name
            permissions_list = self.workspaceclient.grants.update(securable_type=securable_type,
                                                                  full_name=securable_name,
                                                                  changes=[
                                                                      permissions_change]
                                                                  )
            return [permissions_list]
        except Exception as ex:
            logger.error(
                f"Error occurred in class: {self.__class__.__name__} method: {inspect.currentframe().f_code.co_name} with Error: {ex}")
        return []
    
    def getgrantlists(self) -> dict:
        """
        returns a dictionary of Grant Privileges for each Grant Type based on the
        configuration data in catalog_groups.json file under config directory
        """
        dict_privileges = {}
        config_path = os.path.join(
            os.getcwd() + f"\\src\\config\\{utils.convert_to_lowercase(self.env)}\\catalog_groups.json")
        with open(config_path, 'r') as file:
            config = json.load(file)
        for grant_type in config["grant-privileges"]:
            list_privileges = []
            for type in grant_type["type"]:
                list_privileges.append(getattr(Privilege, type))
            dict_privileges[grant_type["name"]] = list_privileges
       # logging.info(f"The dictionary of privileges is : {dict_privileges}")
        return dict_privileges

    def createCatalog(self, name: str, **kwargs) -> CatalogInfo:
        """
            Method to create a new catalog if it doesnt exist
            :param ame:str (mandatory)
            String that represents the name of the new catalog
            :param **kwargs:arguments 
            arguments to provide additional paramters like comment, connection_name, storage_root
            : returns: :CatalogInfo object
        """
        #
        # check for existing catalog
        catalogInfo = CatalogInfo()
        try:
                if 'comment' in kwargs:
                    self.comment = kwargs['comment']
                if 'connection_name' in kwargs:
                    self.connection_name = kwargs['connection_name']
                if 'storage_root' in kwargs:
                    self.storage_root = kwargs['storage_root']
                return self.workspaceclient.catalogs.create(name, comment=self.comment)
        except Exception as ex:
            logger.error(
                f"Error occurred in class: {self.__class__.__name__} method: {inspect.currentframe().f_code.co_name} with Error: {ex}")
        return catalogInfo
        
    def createSchema(self, catalog_name: str, schema: str, comment: str = "") -> SchemaInfo:
        """
            Creates a new Schema returning the schemainfo return variable
            :param catalog_name:str (mandatory)
            String that represents the catalog name to create the schema
            :param schema:str (mandatory)
            String that represents the name of the new schema to be created
            :param comment:str 
            String that represents the description of the schema
            : returns: :schemaInfo Object
        """
        return self.workspaceclient.schemas.create(name=schema, catalog_name=catalog_name, comment=comment)
       


