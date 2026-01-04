
from typing import Optional
import inspect
import json
from databricks.sdk import AccountClient
from databricks.sdk.service.iam import WorkspacePermission, Patch, PatchSchema, PatchOp
from core.utils import utils

import logging
logger = logging.getLogger('databricks.sdk')

class accountgroups:
    def __init__(self, account_client: AccountClient):
        self.accountclient = account_client

    def fetchgroupId(self, groupname: str, filter: Optional[str] = None) -> str:
        for group in self.accountclient.groups.list():
            if utils.convert_to_lowercase(group.display_name) == utils.convert_to_lowercase(groupname):
                return group.id
        return ''
    
    def fetchserviceprincipalId(self, serviceprincipal: str) -> str:
        for sp in self.accountclient.service_principals.list():
            if utils.convert_to_lowercase(sp.display_name) == utils.convert_to_lowercase(serviceprincipal):
                return sp.id
        return ''
    
    def get_user_groups(self):
        try:
            logger.info("Creating account cline to fetch the users")
            if not self.accountclient:
                logger.error(
                    "Account client is not initialized and it is required to perform account level operations")
            groups = self.accountclient.groups.list()
            for group in groups:
                logger.info(
                    "Display the roles for the group : {group.id} - {group.external_id}")
        except Exception as ex:
            # handle all exceptions
            print(f"An error occurred : {ex}")

    def create_resource_group(self, groupname: str) -> str:
        """Create a new resource facing group
        Creates a group in databricks account with a unique name, using the supplied group details
        Checks for the existance of the group before trying to create it, if the groups already exists returns
        the group id

        :param groupname:str (mandatory)
            String that represents a human-readable group name
        : returns: :str group id
        """
        try:
            if not self.accountclient:
                logger.error(
                    "Account client is not initialized and it is required to perform account level operations")
                return ''
            else:
                groups = self.accountclient.groups.list()
                for group in groups:
                    if group.display_name == groupname:
                        logger.info(
                            f"group {groupname} already exists with groupID :{group.id}")
                        return group.id
                logger.info("group doesn't exist so it will be created")
                groupid = self.accountclient.groups.create(
                    display_name=groupname)
                logger.info(
                    f"group with name {groupname} created successfully with group id : {groupid}")
                return groupid.id
        except Exception as ex:
            logger.error(
                f"exception occurred in class accountgroups calling create_user_group with error :{ex}")
            return ''

    def assign_resource_group_to_workspace(self, principalid: str, workspace_id: int):
        """
        Assigns a unity catalog account level group to a workspace
        Return the permission assignment dictionary resultset

        :param principalid str (mandatory)
            String that represents a human-readable databricks group id
        : returns: :dict permission assignment
        """
        try:
            if self.accountclient:
                permission_assignment = self.accountclient.workspace_assignment.update(workspace_id=workspace_id,
                                                                                       principal_id=principalid,
                                                                                       permissions=[WorkspacePermission.USER])
                logger.info(
                    f"Workpsace assignment completed {permission_assignment.as_dict()}")
                return permission_assignment.as_dict()

            else:
                logging.error("Account client is not initialized")
        except Exception as ex:
            logger.error(
                f"Exception in accountmanagement class with method assign_resource_group_to_workspace: {ex}")
            return ''

    def update_resource_group(self, groupname: str, subgroups: list[str], type: str) -> None:
        """
        Update an existing resource facing group by adding the provided subgroups as members
        of the group forming a parent-child relationship

        :param groupname:str (mandatory)
            String that represents the name of an existing resource facing group
        :param subgroups:list[str] (mandatory)
            List of strings that represent user groups that need to be added to the group
            with name as in first parameter
        : returns: :str
        """
        try:
            if not self.accountclient:
                logger.error(
                    "Account client is not initialized and it is required to perform account level operations")
                return ''
            else:
                #
                # fetch the group id of the provided group name
                fetchmethod = getattr(self, f"fetch{utils.convert_to_lowercase(type)}Id")
                #  fetching the group id of the resource group to which the Service Principal/user AD group will be added as child item
                rgroupid = self.fetchgroupId(groupname)
                ugroupdids = []
                #  loop through the list of SPs or user AD groups fetching the databricks ids
                for group in subgroups:
                    ugroupdids.append(fetchmethod(group))
                logger.info(f"the groupid is {rgroupid} and subgroup ids: {ugroupdids}")
                if rgroupid:
                    patchbody = Patch()
                    patchbody.op = PatchOp.ADD
                    json_payload = {}
                    json_payload["members"] = []
                    for value in ugroupdids:
                        json_element = {}
                        json_element["value"] = value
                        json_payload["members"].append(json_element)
                
                    logging.info(json.dumps(json_payload))
                    patchbody.value = json.dumps(json_payload)
                    self.accountclient.groups.patch(id=rgroupid,
                                                operations=[patchbody])
                    logger.info(
                        f"Successfully update group with name: {groupname} adding members {subgroups}")
        except Exception as ex:
            logging.error(
                f"Error occurred in class: {self.__class__.__name__} method: {inspect.currentframe().f_code.co_name} with Error: {ex}")
