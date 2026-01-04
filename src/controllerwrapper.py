import json
import os
from dotenv import load_dotenv
import configparser
import inspect
import logging
from databricks.sdk.service.iam import PermissionLevel
from databricks.sdk import AccountClient
from databricks.sdk import WorkspaceClient
from account import accountmanagement as accountmanagement
from workspace import workspacemanagement as wspace
from databricks.sdk.service.catalog import SecurableType, Privilege, CatalogInfo, SchemaInfo
from core.utils import utils

class controllerwrapper:
    def __init__(self, env):
        load_dotenv()
        self.config = configparser.ConfigParser()
        self.config.read('.env')
        self.env = utils.convert_to_lowercase(env)
        # self.account_client = AccountClient(profile="BFSACCOUNT")
        self.account_client = AccountClient(client_id=self.config['bfsaccount']['client_id'],
                                            client_secret=self.config['bfsaccount']['client_secret'],
                                            account_id=self.config['bfsaccount']['account_id'],
                                            host=self.config['bfsaccount']['host'])
        #  self.account_client = ""
        self.workspace_client = WorkspaceClient(host=self.config[self.env]['host'],
                                                token=self.config[self.env]['token'])
        self.workspace_mgt = wspace.workspace(
            workpace_client=self.workspace_client, env=env)
        self.logger = logging.getLogger('databricks.sdk')

    def create_and_assign_resourcegroup(self):
        """
        Method to create a resource facing group at databricks account level and
        assign to the respective workspace for the provided workspace_id
       """
        try:
            config_path = os.path.join(
                os.getcwd() + f"\\src\\config\\{utils.convert_to_lowercase(self.env)}\\resource_groups.json")
            with open(config_path, 'r') as file:
                config = json.load(file)
            for group in config['groups']:
                get_resource_method = getattr(
                    self.workspace_mgt, utils.convert_to_lowercase('get' + group['resource']['name']))
                list_of_objects = get_resource_method()
                for permission in group['resource']['permissions']:
                    resource_group_name = "dbresource-" + \
                        group['resource']['name'] + "-" + \
                        utils.convert_to_lowercase(
                            permission) + "-" + utils.convert_to_lowercase(self.env)
                    self.logger.info(
                        f"Group name : {resource_group_name}  and Permissions : {permission}")
                    if resource_group_name:
                        sdk = accountmanagement.accountgroups(
                            account_client=self.account_client)
                        groupid = sdk.create_resource_group(
                            resource_group_name)
                        self.logger.info(
                            f"group created successfully with groupd id {groupid}")
                        sdk.assign_resource_group_to_workspace(principalid=groupid,
                                                               workspace_id=self.workspace_client.get_workspace_id())
                        # Assign permissions to the resource facing group

                        if len(list_of_objects) > 0:
                            self.workspace_mgt.assign_permissions_to_group(resource_group_name=resource_group_name,
                                                                           object_type=group['resource']['name'],
                                                                           list_object_id=list_of_objects,
                                                                           permission_level=getattr(
                                                                               PermissionLevel, permission)
                                                                           )
                    else:
                        self.logger.info(
                            f"There are no resources available for type:{group['resource']['name']}")
        except Exception as ex:
            logging.error(
                f"Error occurred in class: {self.__class__.__name__} method: {inspect.currentframe().f_code.co_name} with Error: {ex}")

    def create_and_assign_cataloggroup(self):
        """  
        create account level db groups based on the configuration in catalog_groups.json file.
        Assign the db groups to the respective workspace based on the workspace_id. 
        The methods checks for the existence of a group before trying to create new one.
        For each catalog in the config file, three resource groups will be created corresponding to 
        ALL PRIVILEGES, READ ONLY and READWRITE permissions, with the naming convention
        :param
        """
        try:

            config_path = os.path.join(
                os.getcwd() + f"\\src\\config\\{utils.convert_to_lowercase(self.env)}\\catalog_groups.json")
            with open(config_path, 'r') as file:
                config = json.load(file)
            sdk = accountmanagement.accountgroups(
                account_client=self.account_client)
            dict_privileges = self.workspace_mgt.getgrantlists()
            workspace_catalogs = self.workspace_mgt.getcatalogs()
            for catalog in config["catalogs"]:
                    logging.info(f"catalog name is {catalog.get('name')}")  
                    #
                    # Enhancement to cherry pick the schemas in a catalog for user group assignment
                    # Below code checks for schemas options: ALL or Select Schema names in the list
                    schemaCheck = False
#                   
                    cname = catalog["name"] + f"_{self.env}"
                    if cname in workspace_catalogs:
                        if catalog["schemas"] == "ALL":
                            schemas =  self.workspace_mgt.getschemas(cname=cname)
                        else: 
                            schemas = catalog["schemas"]
                            schemaCheck = True
                    else:  
                            self.workspace_mgt.createCatalog(name=cname,comment="created by SDK automation process")
                            schemas = catalog["schemas"]
                            schemaCheck = True  
                    existingSchemas = self.workspace_mgt.getschemas(cname=cname)      
                    for schema in schemas:
                        if schemaCheck:
                            if schema not in existingSchemas:
                                self.workspace_mgt.createSchema(catalog_name = cname,
                                                         schema = schema, comment= "Created through Automation Process" )
                        for granttype in config["grants"]:
                            resource_group_name = "dbcatalog-" + \
                                catalog["name"] + "-" + \
                                utils.convert_to_lowercase(schema) + "-" + utils.convert_to_lowercase(
                                    granttype) + "-" + utils.convert_to_lowercase(self.env)
                            self.logger.info(
                                f"Group name : {resource_group_name}  and Permissions : {schema}")
                            if resource_group_name:
                                groupid = sdk.create_resource_group(
                                    resource_group_name)
                                self.logger.info(
                                    f"group created successfully with groupd id {groupid}")
                                sdk.assign_resource_group_to_workspace(principalid=groupid,
                                                                       workspace_id=self.workspace_client.get_workspace_id())
                                # Assign permissions to the resource facing group
                                workspace_mgt = wspace.workspace(
                                    workpace_client=self.workspace_client, env=self.env)

                                #
                                # assign grants to the catalog
                                workspace_mgt.assign_grants_to_group(group_name=resource_group_name,
                                                                     securable_name=(
                                                                         catalog["name"] + f"_{self.env}"),
                                                                     securable_type=SecurableType.CATALOG,
                                                                     privileges=[Privilege.USE_CATALOG])
                                #
                                # assign grants to the schema
                                logging.info(f"the grant type is {granttype}")
                                list_privileges = dict_privileges.get(
                                    granttype)
                                workspace_mgt.assign_grants_to_group(group_name=resource_group_name,
                                                                     securable_name=(
                                                                         catalog["name"] + f"_{self.env}." + schema),
                                                                     securable_type=SecurableType.SCHEMA,
                                                                     privileges=list_privileges)

                            else:
                                self.logger.info(
                                    f"There are no resources available for type:{group['resource']['name']}")
        except Exception as ex:
            logging.error(
                f"Error occurred in class: {self.__class__.__name__} method: {inspect.currentframe().f_code.co_name} with Error: {ex}")

    def assign_usergroups_to_resources(self):
        '''
            Method to assign the user groups to resource facing groups based on the 
            variables defined in the user_groups json in config folder
        '''
        try:
            config_path = os.path.join(
                os.getcwd() + f"\\src\\config\\{self.env}\\user_groups.json")
            with open(config_path, 'r') as file:
                config_parser = json.load(file)
                acct_mgt = accountmanagement.accountgroups(
                    account_client=self.account_client)
                for group in config_parser["users"]:
                    user_group = group["group"]["name"]
                    #
                    # adding user group to resource facing groups
                    logging.info(
                        f"Assigning user group :{user_group} to resource facing groups")
                    if user_group is not None:
                        for resource, permission in group["group"]["resource-permissions"].items():
                            acct_mgt.update_resource_group(groupname='dbresource-' + resource + "-" + utils.convert_to_lowercase(permission) + "-" + utils.convert_to_lowercase(self.env),
                                                           subgroups=[user_group], type='group')
                        #
                        # adding user group to catalog grants groups
                        for catalog in group["group"]["grants"]["catalogs"]:
                            logging.info(f"catalog is {catalog['name']}")
                            #
                            # Enhancement to cherry pick the schemas in a catalog for user group assignment
                            # Below code checks for schemas options: ALL or Select Schema names in the list
                            schemas =  self.workspace_mgt.getschemas(cname=catalog + "_" + utils.convert_to_lowercase(self.env)) if catalog["schemas"] == "ALL" else catalog["schemas"]
                            logging.info("looping through the schema list")
                            for schema in schemas:
                                for granttype in catalog["grants"]:
                                    acct_mgt.update_resource_group(groupname='dbcatalog-' + catalog['name'] + "-" + utils.convert_to_lowercase(schema) + "-" + utils.convert_to_lowercase(granttype) + "-" + utils.convert_to_lowercase(self.env),
                                                                   subgroups=[user_group], type='group')
                    else:
                        logging.info(
                            "user group name is missing in the config file")

        except Exception as ex:
            logging.error(
                f"Error occurred in class: {self.__class__.__name__} method: {inspect.currentframe().f_code.co_name} with Error: {ex}")

    def assign_serviceprincipals_to_resources(self):
        '''
            Method to assign the user groups to resource facing groups based on the 
            variables defined in the user_groups json in config folder
        '''
        try:
            config_path = os.path.join(
                os.getcwd() + f"\\src\\config\\{self.env}\\serviceprincipals.json")
            with open(config_path, 'r') as file:
                config_parser = json.load(file)
                acct_mgt = accountmanagement.accountgroups(
                    account_client=self.account_client)
                for group in config_parser["serviceaccounts"]:
                    serviceprincipal = group["serviceprincipal"]["name"]
                    #
                    # adding user group to resource facing groups
                    logging.info(
                        f"Assigning service principal :{serviceprincipal} to resource facing groups")
                    if serviceprincipal is not None:
                        for resource, permission in group["serviceprincipal"]["resource-permissions"].items():
                            acct_mgt.update_resource_group(groupname='dbresource-' + resource + "-" + utils.convert_to_lowercase(permission) + "-" + utils.convert_to_lowercase(self.env),
                                                           subgroups=[serviceprincipal], type='serviceprincipal')
                        #
                        # adding user group to catalog grants groups
                        for catalog in group["serviceprincipal"]["grants"]["catalogs"]:
                            logging.info(f"catalog is {catalog['name']}")
                            schemalist = []
                            if catalog.get("schema") is not None:
                                schemalist = catalog["schema"]
                            else:
                                schemalist = self.workspace_mgt.getschemas(
                                    cname=catalog['name'] + "_" + utils.convert_to_lowercase(self.env))
                            logging.info("looping through the schema list")
                            for schema in schemalist:
                                for granttype in catalog["grants"]:
                                    acct_mgt.update_resource_group(groupname='dbcatalog-' + catalog['name'] + "-" + schema + "-" + utils.convert_to_lowercase(granttype) + "-" + utils.convert_to_lowercase(self.env),
                                                                   subgroups=[serviceprincipal], type='serviceprincipal')
                    else:
                        logging.info(
                            "user group name is missing in the config file")

        except Exception as ex:
            logging.error(
                f"Error occurred in class: {self.__class__.__name__} method: {inspect.currentframe().f_code.co_name} with Error: {ex}")

    def create_schema_with_groups(self, catalog_name: str, name: str, comment: str) -> SchemaInfo:
        """
            Method to create new schemas in an existing or new catalog along with 
            relevent db grant groups
            :param catalog_name: name of the catalog for the new schema
            :param name: new schema name
            :param comment: optional parameter providing description of the schema
            :returns 
        """
        #
        # check for existence of the catalog and create new one if it doesnt exist
        schema_info = SchemaInfo()
        catalog_info = CatalogInfo()
        catalog_info = self.workspace_mgt.createCatalog(name=catalog_name, comment="")
        if catalog_info.name:  
            logging.info("Catalog details : {catalog}")
            
            schema_info = self.workspace_mgt.createSchema(catalog_info.name, name)
            logging.info(f"Schema created with the name : {schema_info.full_name}")
            return schema_info
        return schema_info

    #   Test method

    def testgetdirectories(self, catalog: str):
        # logging.info(f"the list of directories: {self.workspace_mgt.getgrantlists().get("READWRITE")}")
        config_path = os.path.join(
            os.getcwd() + f"\\src\\config\\{utils.convert_to_lowercase(self.env)}\\user_groups.json")
        self.workspace_mgt.getschemas(
            cname=catalog + "_" + utils.convert_to_lowercase(self.env))
        try:
            with open(config_path, 'r') as file:
                config = json.load(file)
                for group in config["users"]:
                    user_group = group["group"]["name"]
                    logging.info(f"group name is {user_group}")
                    for catalog in group["group"]["grants"]["catalogs"]:
                        schemalist = []
                        if catalog.get("schema") is not None:
                            schemalist = catalog["schema"]
                        else:
                            logging.info("fetch the schema")

        except Exception as ex:
            logging.info(f"exception message is {ex}")

    #   Test method
    def testenvvariables(self):
        load_dotenv()
        config = configparser.ConfigParser()
        config.read('.env')
        logging.info(f"{config[utils.convert_to_lowercase(self.env)]['host']}")
